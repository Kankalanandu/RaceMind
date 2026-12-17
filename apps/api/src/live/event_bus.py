import asyncio
import logging
from typing import Any, Dict, List, Optional

from src.live.connection_manager import connection_manager
from src.live.ws_schemas import WebSocketEnvelope, WSEventType

logger = logging.getLogger("racemind.event_bus")


class LiveEventBus:
    """
    In-memory, non-blocking asynchronous event bus for race events.
    Assigns strictly ordered sequence IDs per session and delivers
    events directly to the connection manager.
    """

    def __init__(self):
        self._sequences: Dict[int, int] = {}
        self._lock = asyncio.Lock()

    def get_current_sequence(self, session_id: int) -> int:
        return self._sequences.get(session_id, 0)

    def _next_sequence(self, session_id: int) -> int:
        seq = self._sequences.get(session_id, 0) + 1
        self._sequences[session_id] = seq
        return seq

    async def publish(
        self,
        session_id: int,
        event_type: str,
        payload: Dict[str, Any],
        race_id: Optional[int] = None,
    ) -> WebSocketEnvelope:
        async with self._lock:
            seq = self._next_sequence(session_id)

        envelope = WebSocketEnvelope(
            version="1",
            type=event_type,
            session_id=session_id,
            sequence=seq,
            payload=payload,
        )

        await connection_manager.broadcast_to_session(session_id, envelope)
        return envelope

    async def publish_snapshot(
        self, session_id: int, snapshot: Dict[str, Any]
    ) -> WebSocketEnvelope:
        return await self.publish(
            session_id=session_id,
            event_type=WSEventType.INITIAL_SNAPSHOT.value,
            payload=snapshot,
        )

    async def publish_timing_update(
        self, session_id: int, timing_tower: List[Dict[str, Any]]
    ) -> WebSocketEnvelope:
        return await self.publish(
            session_id=session_id,
            event_type=WSEventType.TIMING_UPDATE.value,
            payload={"timing_tower": timing_tower},
        )

    async def publish_session_state(
        self, session_id: int, state: Dict[str, Any]
    ) -> WebSocketEnvelope:
        return await self.publish(
            session_id=session_id,
            event_type=WSEventType.SESSION_STATUS.value,
            payload={"session_state": state},
        )

    async def publish_telemetry(
        self, session_id: int, telemetry: Dict[str, Any]
    ) -> WebSocketEnvelope:
        return await self.publish(
            session_id=session_id,
            event_type=WSEventType.TELEMETRY_UPDATE.value,
            payload=telemetry,
        )


event_bus = LiveEventBus()
