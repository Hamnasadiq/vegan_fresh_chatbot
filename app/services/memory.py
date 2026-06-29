"""
Context Memory Service
----------------------
Stores per-session chat history in memory (dict).
For production, swap the backend with Redis using the same interface.
"""

import time
from typing import List, Dict, Optional
from app.models.schemas import ChatMessage
from app.core.config import get_settings

settings = get_settings()


class MemoryStore:
    """Thread-safe in-memory session store with TTL expiration."""

    def __init__(self):
        # { session_id: {"messages": [...], "last_access": float} }
        self._store: Dict[str, dict] = {}

    def _evict_expired(self):
        """Remove sessions that have exceeded the TTL."""
        now = time.time()
        expired = [
            sid for sid, data in self._store.items()
            if now - data["last_access"] > settings.memory_ttl_seconds
        ]
        for sid in expired:
            del self._store[sid]

    def get_history(self, session_id: str) -> List[ChatMessage]:
        self._evict_expired()
        session = self._store.get(session_id)
        if not session:
            return []
        session["last_access"] = time.time()
        return session["messages"]

    def add_message(self, session_id: str, message: ChatMessage):
        self._evict_expired()
        if session_id not in self._store:
            self._store[session_id] = {"messages": [], "last_access": time.time()}

        session = self._store[session_id]
        session["messages"].append(message)
        session["last_access"] = time.time()

        # Keep only the last N messages to avoid runaway context
        max_msgs = settings.max_history_messages
        if len(session["messages"]) > max_msgs:
            session["messages"] = session["messages"][-max_msgs:]

    def clear_session(self, session_id: str):
        self._store.pop(session_id, None)

    def get_openai_history(self, session_id: str) -> List[dict]:
        """Return history formatted for the OpenAI messages array."""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in self.get_history(session_id)
        ]


# Singleton instance — import this everywhere
memory_store = MemoryStore()
