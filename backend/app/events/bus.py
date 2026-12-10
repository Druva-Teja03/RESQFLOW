import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.system import AuditLog, Notification


class EventBus:
    """In-process SSE fan-out backed by durable DB notifications & audit logs."""

    def __init__(self) -> None:
        self._subscribers: List[asyncio.Queue[str]] = []

    def subscribe(self) -> asyncio.Queue[str]:
        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
        self._subscribers.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[str]) -> None:
        if queue in self._subscribers:
            self._subscribers.remove(queue)

    async def publish(
        self,
        event_type: str,
        payload: Dict[str, Any],
        db: Optional[AsyncSession] = None,
        notification_title: Optional[str] = None,
        notification_message: Optional[str] = None,
        severity: str = "INFO",
        source_type: str = "REAL",
        link: Optional[str] = None,
    ) -> None:
        event_envelope = {
            "id": str(uuid.uuid4()),
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source_type": source_type,
            "payload": payload,
        }
        serialized = json.dumps(event_envelope)

        for queue in list(self._subscribers):
            try:
                queue.put_nowait(serialized)
            except asyncio.QueueFull:
                pass

        if db is not None and notification_title and notification_message:
            db.add(
                Notification(
                    title=notification_title,
                    message=notification_message,
                    severity=severity,
                    category=event_type,
                    source_type=source_type,
                    link=link,
                )
            )

    async def stream(self) -> AsyncGenerator[str, None]:
        queue = self.subscribe()
        try:
            yield f"event: connected\ndata: {json.dumps({'status': 'connected'})}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield f": keepalive {datetime.now(timezone.utc).isoformat()}\n\n"
        finally:
            self.unsubscribe(queue)


event_bus = EventBus()


async def record_audit(
    db: AsyncSession,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    actor_id: Optional[uuid.UUID] = None,
    actor_email: Optional[str] = None,
    actor_role: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            actor_email=actor_email,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
        )
    )
