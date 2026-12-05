from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
import threading
import time
from uuid import uuid4

from groq.types.chat import ChatCompletionMessageParam


@dataclass
class SessionRecord:
    """In-memory state for a single interactive conversation session."""

    session_id: str
    history: list[ChatCompletionMessageParam]
    awaiting_jd: bool = False
    created_at: float = field(default_factory=time.monotonic)
    updated_at: float = field(default_factory=time.monotonic)


class SessionStore:
    """Thread-safe bounded in-memory session store with TTL eviction."""

    def __init__(self, max_sessions: int = 200, ttl_seconds: int = 3600) -> None:
        self._max_sessions = max(1, max_sessions)
        self._ttl_seconds = max(1, ttl_seconds)
        self._lock = threading.Lock()
        self._sessions: OrderedDict[str, SessionRecord] = OrderedDict()

    def _evict_expired(self, now: float) -> None:
        expired_ids = [
            sid for sid, record in self._sessions.items() if (now - record.updated_at) > self._ttl_seconds
        ]
        for sid in expired_ids:
            self._sessions.pop(sid, None)

    def get_or_create(
        self,
        session_id: str | None,
        history_factory: Callable[[], list[ChatCompletionMessageParam]],
    ) -> tuple[str, SessionRecord]:
        """Return an existing session or initialize a new one using `history_factory`."""
        now = time.monotonic()
        with self._lock:
            self._evict_expired(now)

            if session_id and session_id in self._sessions:
                record = self._sessions[session_id]
                record.updated_at = now
                self._sessions.move_to_end(session_id)
                return session_id, record

        # Build initial history outside the lock because knowledge loading may do I/O.
        initial_history = history_factory()
        new_id = session_id or str(uuid4())

        with self._lock:
            self._evict_expired(now)
            if new_id in self._sessions:
                record = self._sessions[new_id]
                record.updated_at = now
                self._sessions.move_to_end(new_id)
                return new_id, record

            while len(self._sessions) >= self._max_sessions:
                self._sessions.popitem(last=False)

            record = SessionRecord(
                session_id=new_id,
                history=initial_history,
                created_at=now,
                updated_at=now,
            )
            self._sessions[new_id] = record
            return new_id, record

    def get(self, session_id: str) -> SessionRecord | None:
        """Fetch an active session without creating one."""
        now = time.monotonic()
        with self._lock:
            self._evict_expired(now)
            record = self._sessions.get(session_id)
            if record is not None:
                record.updated_at = now
                self._sessions.move_to_end(session_id)
            return record

    def delete(self, session_id: str) -> bool:
        """Delete a session by ID, returning True if it existed."""
        with self._lock:
            return self._sessions.pop(session_id, None) is not None

    def clear(self) -> None:
        """Remove all stored sessions."""
        with self._lock:
            self._sessions.clear()

    def count(self) -> int:
        """Return the number of active non-expired sessions."""
        now = time.monotonic()
        with self._lock:
            self._evict_expired(now)
            return len(self._sessions)
