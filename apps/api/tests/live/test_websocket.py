import datetime
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect

from src.core.security import create_access_token
from src.live.connection_manager import ClientConnection, LiveConnectionManager
from src.live.ws_schemas import WebSocketEnvelope
from src.models.core import Circuit, Constructor, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop, RaceControlEvent, Stint
from src.models.user import User


@pytest.fixture
def auth_user(db_session: Session) -> User:
    user = db_session.query(User).filter(User.email == "ws_tester@racemind.ai").first()
    if not user:
        user = User(
            email="ws_tester@racemind.ai",
            hashed_password="hashedpassword123",
            full_name="WS Tester",
            is_active=True,
            is_superuser=False,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
    return user


@pytest.fixture
def auth_token(auth_user: User) -> str:
    return create_access_token(subject=auth_user.email)


@pytest.fixture
def seeded_session(db_session: Session) -> RaceSession:
    season = Season(year=2024, source="demo", source_id="2024-ws")
    db_session.add(season)
    db_session.flush()

    circuit = Circuit(name="Silverstone Circuit", source="demo", source_id="SILV-WS")
    db_session.add(circuit)
    db_session.flush()

    race = Race(
        season_id=season.id,
        circuit_id=circuit.id,
        name="British Grand Prix",
        round_number=12,
        date=datetime.date(2024, 7, 7),
        source="demo",
        source_id="R-WS",
    )
    db_session.add(race)
    db_session.flush()

    race_session = RaceSession(race_id=race.id, name="Race", source="demo", source_id="S-WS")
    db_session.add(race_session)
    db_session.flush()

    c1 = Constructor(name="Red Bull Racing", source="demo", source_id="RBR-WS")
    c2 = Constructor(name="Mercedes", source="demo", source_id="MER-WS")
    db_session.add_all([c1, c2])
    db_session.flush()

    d1 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="demo", source_id="1-WS")
    d2 = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="demo", source_id="44-WS")
    db_session.add_all([d1, d2])
    db_session.flush()

    r1 = RaceResult(
        session_id=race_session.id,
        driver_id=d1.id,
        constructor_id=c1.id,
        position=1,
        position_text="1",
        points=25.0,
        laps=52,
        status="Finished",
        source="demo",
    )
    r2 = RaceResult(
        session_id=race_session.id,
        driver_id=d2.id,
        constructor_id=c2.id,
        position=2,
        position_text="2",
        points=18.0,
        laps=52,
        status="Finished",
        source="demo",
    )
    db_session.add_all([r1, r2])

    for lap_num in range(1, 15):
        db_session.add(
            Lap(
                session_id=race_session.id,
                driver_id=d1.id,
                lap_number=lap_num,
                lap_duration=90.5,
                sector_1_duration=28.1,
                sector_2_duration=32.2,
                sector_3_duration=30.2,
                source="demo",
            )
        )
        db_session.add(
            Lap(
                session_id=race_session.id,
                driver_id=d2.id,
                lap_number=lap_num,
                lap_duration=91.0,
                sector_1_duration=28.3,
                sector_2_duration=32.4,
                sector_3_duration=30.3,
                source="demo",
            )
        )

    db_session.add(
        Stint(
            session_id=race_session.id,
            driver_id=d1.id,
            stint_number=1,
            compound="MEDIUM",
            lap_start=1,
            lap_end=14,
            tyre_age_at_start=0,
            source="demo",
        )
    )
    db_session.add(
        PitStop(
            session_id=race_session.id,
            driver_id=d1.id,
            lap_number=14,
            pit_duration=2.4,
            lane_duration=21.5,
            source="demo",
        )
    )
    db_session.add(
        RaceControlEvent(
            session_id=race_session.id,
            timestamp=datetime.datetime.now(datetime.timezone.utc),
            lap_number=5,
            category="Flag",
            message="GREEN FLAG",
            source="demo",
        )
    )
    db_session.commit()
    db_session.refresh(race_session)
    return race_session


def _ws_authenticate(websocket, token: str):
    """Consume initial connection_status and complete post-connect authenticate handshake."""
    init_msg = websocket.receive_json()
    assert init_msg["type"] == "connection_status"
    assert init_msg["payload"]["authenticated"] is False

    websocket.send_json({"type": "authenticate", "token": token})
    auth_msg = websocket.receive_json()
    assert auth_msg["type"] == "connection_status"
    assert auth_msg["payload"]["status"] == "authenticated"
    assert auth_msg["payload"]["authenticated"] is True
    return auth_msg


def test_ws_rejects_query_string_token(client: TestClient, auth_token: str):
    """Query string tokens must be rejected (1008) so JWTs never leak into URLs or proxy logs."""
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/ws/live?token={auth_token}"):
            pass
    assert exc_info.value.code == 1008


def test_ws_rejects_missing_or_invalid_token(client: TestClient):
    """Sending an invalid token in authenticate envelope must return UNAUTHORIZED and close (1008)."""
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/live") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "authenticate", "token": "invalid.token.signature"})
            err = websocket.receive_json()
            assert err["type"] == "error"
            assert err["payload"]["code"] == "UNAUTHORIZED"
            websocket.receive_json()
    assert exc_info.value.code == 1008


def test_ws_rejects_expired_token(client: TestClient, auth_user: User):
    """Authenticating with an expired token must fail with UNAUTHORIZED and close with 1008."""
    expired_token = create_access_token(
        subject=auth_user.email, expires_delta=timedelta(minutes=-30)
    )
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/live") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "authenticate", "token": expired_token})
            err = websocket.receive_json()
            assert err["type"] == "error"
            assert err["payload"]["code"] == "UNAUTHORIZED"
            websocket.receive_json()
    assert exc_info.value.code == 1008


def test_ws_rejects_unauthenticated_subscribe_and_resync(client: TestClient, seeded_session: RaceSession):
    """Unauthenticated clients must be blocked from subscribing or fetching snapshots."""
    with client.websocket_connect("/ws/live") as websocket:
        websocket.receive_json()  # connected, authenticated=False
        for msg_type in ("subscribe", "request_snapshot"):
            websocket.send_json({"type": msg_type, "session_id": seeded_session.id})
            err = websocket.receive_json()
            assert err["type"] == "error"
            assert err["payload"]["code"] == "UNAUTHORIZED"


def test_ws_authenticated_connection_success(client: TestClient, auth_token: str):
    """Connecting without query token and authenticating via envelope succeeds."""
    with client.websocket_connect("/ws/live") as websocket:
        auth_msg = _ws_authenticate(websocket, auth_token)
        assert auth_msg["payload"]["user_email"] == "ws_tester@racemind.ai"


def test_ws_post_connection_authentication(client: TestClient, auth_token: str):
    """Connecting without query param and authenticating via message envelope succeeds."""
    with client.websocket_connect("/ws/live") as websocket:
        _ws_authenticate(websocket, auth_token)


def test_ws_post_connection_invalid_auth(client: TestClient):
    """Sending an invalid token in authenticate message results in error and close."""
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/live") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "authenticate", "token": "bad.token"})
            err_msg = websocket.receive_json()
            assert err_msg["type"] == "error"
            assert err_msg["payload"]["code"] == "UNAUTHORIZED"
            websocket.receive_json()


def test_ws_ping_pong_heartbeat(client: TestClient, auth_token: str):
    """Ping message triggers pong response with server timestamp."""
    with client.websocket_connect("/ws/live") as websocket:
        _ws_authenticate(websocket, auth_token)
        websocket.send_json({"type": "ping", "client_time": 99999})
        pong = websocket.receive_json()
        assert pong["type"] == "pong"
        assert pong["payload"]["client_time"] == 99999
        assert "timestamp" in pong


def test_ws_subscribe_and_initial_snapshot(
    client: TestClient, auth_token: str, seeded_session: RaceSession
):
    """Subscribing to a session immediately returns a complete initial snapshot."""
    with client.websocket_connect("/ws/live") as websocket:
        _ws_authenticate(websocket, auth_token)
        websocket.send_json(
            {
                "type": "subscribe",
                "session_id": seeded_session.id,
                "driver_1": "VER",
                "driver_2": "HAM",
            }
        )
        snapshot = websocket.receive_json()
        assert snapshot["type"] == "initial_snapshot"
        assert snapshot["session_id"] == seeded_session.id
        payload = snapshot["payload"]
        assert "session_state" in payload
        assert "timing_tower" in payload
        assert "race_control" in payload
        assert "pit_alerts" in payload
        assert "telemetry" in payload
        assert len(payload["timing_tower"]) >= 2


def test_ws_subscribe_nonexistent_session(client: TestClient, auth_token: str):
    """Subscribing to an unknown session ID returns SESSION_NOT_FOUND error."""
    with client.websocket_connect("/ws/live") as websocket:
        _ws_authenticate(websocket, auth_token)
        websocket.send_json({"type": "subscribe", "session_id": 999999})
        err = websocket.receive_json()
        assert err["type"] == "error"
        assert err["payload"]["code"] == "SESSION_NOT_FOUND"


def test_ws_broadcast_on_session_tick(
    client: TestClient, auth_token: str, seeded_session: RaceSession
):
    """Replay tick on session publishes real-time broadcast envelopes to subscribed client."""
    with client.websocket_connect("/ws/live") as websocket:
        _ws_authenticate(websocket, auth_token)
        websocket.send_json({"type": "subscribe", "session_id": seeded_session.id})
        _ = websocket.receive_json()  # initial_snapshot

        # Trigger tick via HTTP POST
        res = client.post(f"/api/v1/live/sessions/{seeded_session.id}/tick?step=1")
        assert res.status_code == 200

        # Receive broadcast updates
        msg1 = websocket.receive_json()
        assert msg1["session_id"] == seeded_session.id
        assert msg1["sequence"] is not None
        assert msg1["type"] in ["session_status", "timing_update", "race_control", "pit_alerts"]


def test_ws_backpressure_and_queue_drop():
    """Verify that slow consumers with full queues drop stale intermediate messages."""
    import asyncio

    manager = LiveConnectionManager(max_queue_size=2)
    dummy_ws = object()
    client = ClientConnection(websocket=dummy_ws, max_queue_size=2)

    e1 = WebSocketEnvelope(type="timing_update", payload={"lap": 1})
    e2 = WebSocketEnvelope(type="timing_update", payload={"lap": 2})
    e3 = WebSocketEnvelope(type="timing_update", payload={"lap": 3})

    async def run_test():
        await manager.enqueue_message(client, e1)
        await manager.enqueue_message(client, e2)
        assert client.send_queue.qsize() == 2

        # 3rd message forces drop of e1
        success = await manager.enqueue_message(client, e3)
        assert success is True
        assert manager.stats["dropped_messages"] == 1
        assert client.send_queue.qsize() == 2

        # Oldest left in queue should now be e2, followed by e3
        first_out = await client.send_queue.get()
        assert first_out.payload["lap"] == 2
        second_out = await client.send_queue.get()
        assert second_out.payload["lap"] == 3

    asyncio.run(run_test())


def test_ws_metrics_endpoint(client: TestClient, auth_token: str, db_session: Session):
    """Verify WebSocket and system metrics endpoints enforce superuser RBAC."""
    assert client.get("/api/v1/live/ws-metrics").status_code == 401
    assert client.get("/api/v1/live/ws-metrics", headers={"Authorization": f"Bearer {auth_token}"}).status_code == 403

    admin = User(
        email="ws_admin_metrics@racemind.ai",
        hashed_password="hashedpassword123",
        full_name="WS Admin",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    db_session.commit()
    admin_headers = {"Authorization": f"Bearer {create_access_token(subject=admin.email)}"}

    res = client.get("/api/v1/live/ws-metrics", headers=admin_headers)
    assert res.status_code == 200
    metrics = res.json()
    assert "total_connections_attempted" in metrics
    assert "active_connections" in metrics
    assert "messages_sent" in metrics
    assert "dropped_messages" in metrics

    # Also verify system metrics includes websocket
    sys_res = client.get("/api/v1/metrics", headers=admin_headers)
    assert sys_res.status_code == 200
    assert "websocket" in sys_res.json()


def test_ws_session_scoping(
    client: TestClient, auth_token: str, seeded_session: RaceSession
):
    """Verify that events on another session are never delivered to a client on a different session."""
    import asyncio

    from src.live.event_bus import event_bus

    with client.websocket_connect("/ws/live") as websocket:
        _ws_authenticate(websocket, auth_token)
        websocket.send_json({"type": "subscribe", "session_id": seeded_session.id})
        _ = websocket.receive_json()  # initial_snapshot

        # Broadcast on an unrelated session ID (e.g. 8888)
        asyncio.run(event_bus.publish(8888, "timing_update", {"lap": 99}))

        # Send ping to confirm connection is still alive and no cross-talk occurred
        websocket.send_json({"type": "ping", "client_time": 42})
        pong = websocket.receive_json()
        assert pong["type"] == "pong"
        assert pong["payload"]["client_time"] == 42

