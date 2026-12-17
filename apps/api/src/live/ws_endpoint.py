import json
import logging
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from jwt import InvalidTokenError
from racemind_config import settings
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.live.connection_manager import connection_manager
from src.live.event_bus import event_bus
from src.live.service import live_race_service
from src.live.ws_schemas import (
    WebSocketEnvelope,
    WSErrorCode,
    WSEventType,
    WSInboundMessage,
)
from src.models.event import Session as RaceSession
from src.repositories.core import user_repo

logger = logging.getLogger("racemind.ws")
router = APIRouter(tags=["WebSocket Real-Time Streaming"])


def authenticate_token(token: str, db: Session) -> Optional[tuple[int, str]]:
    """
    Validates a JWT token and returns (user_id, email) if valid and active.
    Returns None if token is invalid, expired, or user is inactive.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        email: str = payload.get("sub")
        if not email:
            return None
    except (InvalidTokenError, Exception):
        return None

    user = user_repo.get_by_email(db, email=email)
    if not user or not user.is_active:
        return None
    return user.id, user.email


async def send_direct_envelope(websocket: WebSocket, envelope: WebSocketEnvelope):
    client = connection_manager.get_client(websocket)
    if client:
        await connection_manager.enqueue_message(client, envelope)


@router.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    connection_manager.stats["total_connections_attempted"] += 1
    token = websocket.query_params.get("token")

    user_info = None
    if token:
        user_info = authenticate_token(token, db=db)
        if not user_info:
            connection_manager.stats["rejected_connections"] += 1
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    await websocket.accept()

    user_id = user_info[0] if user_info else None
    user_email = user_info[1] if user_info else None

    client = await connection_manager.register_connection(
        websocket=websocket,
        user_id=user_id,
        user_email=user_email,
    )

    # Send initial connection acknowledgment
    ack_envelope = WebSocketEnvelope(
        type=WSEventType.CONNECTION_STATUS.value,
        payload={
            "status": "connected",
            "authenticated": client.authenticated,
            "user_email": client.user_email,
        },
    )
    await send_direct_envelope(websocket, ack_envelope)

    try:
        while True:
            raw_text = await websocket.receive_text()
            try:
                data = json.loads(raw_text)
                msg = WSInboundMessage(**data)
            except Exception as exc:
                err_envelope = WebSocketEnvelope(
                    type=WSEventType.ERROR.value,
                    payload={
                        "code": WSErrorCode.INVALID_PAYLOAD.value,
                        "message": f"Malformed payload: {exc}",
                    },
                )
                await send_direct_envelope(websocket, err_envelope)
                continue

            # 1. Authenticate message (for clients that did not authenticate via query param)
            if msg.type == "authenticate":
                if not msg.token:
                    err_envelope = WebSocketEnvelope(
                        type=WSEventType.ERROR.value,
                        payload={
                            "code": WSErrorCode.UNAUTHORIZED.value,
                            "message": "Token missing in authenticate message",
                        },
                    )
                    await send_direct_envelope(websocket, err_envelope)
                    continue

                auth_result = authenticate_token(msg.token, db=db)
                if not auth_result:
                    connection_manager.stats["rejected_connections"] += 1
                    err_envelope = WebSocketEnvelope(
                        type=WSEventType.ERROR.value,
                        payload={
                            "code": WSErrorCode.UNAUTHORIZED.value,
                            "message": "Invalid or expired token",
                        },
                    )
                    await send_direct_envelope(websocket, err_envelope)
                    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                    break

                client.user_id = auth_result[0]
                client.user_email = auth_result[1]
                client.authenticated = True

                auth_ack = WebSocketEnvelope(
                    type=WSEventType.CONNECTION_STATUS.value,
                    payload={
                        "status": "authenticated",
                        "authenticated": True,
                        "user_email": client.user_email,
                    },
                )
                await send_direct_envelope(websocket, auth_ack)

            # 2. Ping / Heartbeat
            elif msg.type == "ping":
                connection_manager.record_heartbeat(websocket)
                pong_envelope = WebSocketEnvelope(
                    type=WSEventType.PONG.value,
                    payload={"client_time": data.get("client_time")},
                )
                await send_direct_envelope(websocket, pong_envelope)

            # 3. Subscribe to session
            elif msg.type == "subscribe":
                if not client.authenticated:
                    err_envelope = WebSocketEnvelope(
                        type=WSEventType.ERROR.value,
                        payload={
                            "code": WSErrorCode.UNAUTHORIZED.value,
                            "message": "Authentication required to subscribe",
                        },
                    )
                    await send_direct_envelope(websocket, err_envelope)
                    continue

                if not msg.session_id:
                    err_envelope = WebSocketEnvelope(
                        type=WSEventType.ERROR.value,
                        payload={
                            "code": WSErrorCode.INVALID_PAYLOAD.value,
                            "message": "session_id required for subscription",
                        },
                    )
                    await send_direct_envelope(websocket, err_envelope)
                    continue

                sess = db.query(RaceSession).filter(RaceSession.id == msg.session_id).first()
                if not sess:
                    err_envelope = WebSocketEnvelope(
                        type=WSEventType.ERROR.value,
                        payload={
                            "code": WSErrorCode.SESSION_NOT_FOUND.value,
                            "message": f"Session {msg.session_id} not found",
                        },
                    )
                    await send_direct_envelope(websocket, err_envelope)
                    continue

                # Register subscription
                await connection_manager.subscribe(websocket, msg.session_id)

                # Build & dispatch initial snapshot immediately
                state = live_race_service.get_session_state(db, msg.session_id)
                timing = live_race_service.get_timing_tower(db, msg.session_id)
                race_ctrl = live_race_service.get_race_control(db, msg.session_id)
                pit = live_race_service.get_pit_alerts(db, msg.session_id)
                
                d1 = msg.driver_1 or "VER"
                d2 = msg.driver_2 or "HAM"
                telem = live_race_service.get_telemetry_comparison(
                    db, session_id=msg.session_id, driver_1_code=d1, driver_2_code=d2
                )

                snapshot_payload = {
                    "session_id": msg.session_id,
                    "session_state": state.model_dump(),
                    "timing_tower": [t.model_dump() for t in timing],
                    "race_control": [rc.model_dump() for rc in race_ctrl],
                    "pit_alerts": [p.model_dump() for p in pit],
                    "telemetry": telem.model_dump(),
                }

                snapshot_envelope = WebSocketEnvelope(
                    type=WSEventType.INITIAL_SNAPSHOT.value,
                    session_id=msg.session_id,
                    sequence=event_bus.get_current_sequence(msg.session_id),
                    payload=snapshot_payload,
                )
                await send_direct_envelope(websocket, snapshot_envelope)

            # 4. Unsubscribe
            elif msg.type == "unsubscribe":
                if msg.session_id:
                    await connection_manager.unsubscribe(websocket, msg.session_id)

            # 5. Request fresh snapshot (resync)
            elif msg.type == "request_snapshot":
                if client.authenticated and msg.session_id:
                    state = live_race_service.get_session_state(db, msg.session_id)
                    timing = live_race_service.get_timing_tower(db, msg.session_id)
                    race_ctrl = live_race_service.get_race_control(db, msg.session_id)
                    pit = live_race_service.get_pit_alerts(db, msg.session_id)
                    d1 = msg.driver_1 or "VER"
                    d2 = msg.driver_2 or "HAM"
                    telem = live_race_service.get_telemetry_comparison(
                        db, session_id=msg.session_id, driver_1_code=d1, driver_2_code=d2
                    )
                    snapshot_payload = {
                        "session_id": msg.session_id,
                        "session_state": state.model_dump(),
                        "timing_tower": [t.model_dump() for t in timing],
                        "race_control": [rc.model_dump() for rc in race_ctrl],
                        "pit_alerts": [p.model_dump() for p in pit],
                        "telemetry": telem.model_dump(),
                    }
                    snapshot_envelope = WebSocketEnvelope(
                        type=WSEventType.INITIAL_SNAPSHOT.value,
                        session_id=msg.session_id,
                        sequence=event_bus.get_current_sequence(msg.session_id),
                        payload=snapshot_payload,
                    )
                    await send_direct_envelope(websocket, snapshot_envelope)

    except WebSocketDisconnect:
        await connection_manager.disconnect(websocket)
    except Exception as exc:
        logger.error(f"WebSocket client error: {exc}")
        await connection_manager.disconnect(websocket)
