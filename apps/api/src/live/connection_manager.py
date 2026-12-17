import asyncio
import logging
import time
from typing import Any, Dict, Optional, Set

from fastapi import WebSocket

from src.live.ws_schemas import WebSocketEnvelope

logger = logging.getLogger("racemind.ws")


class ClientConnection:
    def __init__(
        self,
        websocket: WebSocket,
        user_id: Optional[int] = None,
        user_email: Optional[str] = None,
        max_queue_size: int = 100,
    ):
        self.websocket = websocket
        self.user_id = user_id
        self.user_email = user_email
        self.authenticated = user_id is not None
        self.subscriptions: Set[int] = set()
        self.connected_at = time.time()
        self.last_heartbeat = time.time()
        self.send_queue: asyncio.Queue[Optional[WebSocketEnvelope]] = asyncio.Queue(
            maxsize=max_queue_size
        )
        self.sender_task: Optional[asyncio.Task] = None
        self.is_active = True


class LiveConnectionManager:
    """
    Production connection manager for real-time WebSocket clients.
    Handles authentication, session subscriptions, backpressure control,
    bounded queues, heartbeats, and observability metrics.
    """

    def __init__(self, max_queue_size: int = 100):
        self.max_queue_size = max_queue_size
        self._connections: Dict[WebSocket, ClientConnection] = {}
        self._session_subscribers: Dict[int, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

        # Observability Metrics
        self.stats = {
            "total_connections_attempted": 0,
            "successful_connections": 0,
            "rejected_connections": 0,
            "active_connections": 0,
            "messages_sent": 0,
            "dropped_messages": 0,
            "broadcast_count": 0,
            "disconnects": 0,
        }

    async def register_connection(
        self,
        websocket: WebSocket,
        user_id: Optional[int] = None,
        user_email: Optional[str] = None,
    ) -> ClientConnection:
        async with self._lock:
            client = ClientConnection(
                websocket=websocket,
                user_id=user_id,
                user_email=user_email,
                max_queue_size=self.max_queue_size,
            )
            self._connections[websocket] = client
            self.stats["successful_connections"] += 1
            self.stats["active_connections"] = len(self._connections)

            # Start client dedicated sender task
            client.sender_task = asyncio.create_task(self._sender_loop(client))
            return client

    async def _sender_loop(self, client: ClientConnection):
        """Dedicated writer task per client consuming from bounded queue."""
        try:
            while client.is_active:
                envelope = await client.send_queue.get()
                if envelope is None:
                    break
                json_str = envelope.model_dump_json()
                await client.websocket.send_text(json_str)
                self.stats["messages_sent"] += 1
                client.send_queue.task_done()
        except Exception as exc:
            logger.debug(f"Sender loop ended for user {client.user_email}: {exc}")
        finally:
            client.is_active = False

    async def enqueue_message(
        self, client: ClientConnection, envelope: WebSocketEnvelope
    ) -> bool:
        """
        Pushes envelope to client queue. If queue is full (slow consumer),
        drops the oldest stale message to ensure latest race state takes priority.
        """
        if not client.is_active:
            return False

        try:
            client.send_queue.put_nowait(envelope)
            return True
        except asyncio.QueueFull:
            # Drop oldest stale message to prioritize newer race telemetry/positions
            try:
                _ = client.send_queue.get_nowait()
                client.send_queue.task_done()
                self.stats["dropped_messages"] += 1
                client.send_queue.put_nowait(envelope)
                return True
            except Exception:
                self.stats["dropped_messages"] += 1
                return False

    async def subscribe(self, websocket: WebSocket, session_id: int):
        async with self._lock:
            client = self._connections.get(websocket)
            if client:
                client.subscriptions.add(session_id)
                self._session_subscribers.setdefault(session_id, set()).add(websocket)

    async def unsubscribe(self, websocket: WebSocket, session_id: int):
        async with self._lock:
            client = self._connections.get(websocket)
            if client and session_id in client.subscriptions:
                client.subscriptions.remove(session_id)
            if session_id in self._session_subscribers:
                self._session_subscribers[session_id].discard(websocket)

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            client = self._connections.pop(websocket, None)
            if client:
                client.is_active = False
                for sid in list(client.subscriptions):
                    if sid in self._session_subscribers:
                        self._session_subscribers[sid].discard(websocket)

                # Stop sender loop
                try:
                    client.send_queue.put_nowait(None)
                except Exception:
                    pass
                if client.sender_task and not client.sender_task.done():
                    client.sender_task.cancel()

                self.stats["disconnects"] += 1
                self.stats["active_connections"] = len(self._connections)

    async def broadcast_to_session(
        self, session_id: int, envelope: WebSocketEnvelope
    ) -> int:
        """
        Broadcasts an envelope to all clients subscribed to the session.
        Returns the number of clients targeted.
        """
        subscribers = list(self._session_subscribers.get(session_id, set()))
        if not subscribers:
            return 0

        deliveries = 0
        for ws in subscribers:
            client = self._connections.get(ws)
            if client and client.is_active:
                success = await self.enqueue_message(client, envelope)
                if success:
                    deliveries += 1

        self.stats["broadcast_count"] += 1
        return deliveries

    def record_heartbeat(self, websocket: WebSocket):
        client = self._connections.get(websocket)
        if client:
            client.last_heartbeat = time.time()

    def get_client(self, websocket: WebSocket) -> Optional[ClientConnection]:
        return self._connections.get(websocket)

    def get_metrics(self) -> Dict[str, Any]:
        return {
            **self.stats,
            "active_connections": len(self._connections),
            "subscribed_sessions_count": len(self._session_subscribers),
        }


connection_manager = LiveConnectionManager()
