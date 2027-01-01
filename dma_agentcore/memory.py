"""Bounded message history, in memory or on a local SQLite database."""
import sqlite3
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from threading import RLock


@dataclass(frozen=True)
class Message:
    role: str
    content: str

    def __post_init__(self):
        if self.role not in ("system", "user", "assistant"):
            raise ValueError("Invalid role")
        if not isinstance(self.content, str) or not 1 <= len(self.content) <= 65536:
            raise ValueError("Message must contain 1 to 65536 characters")


class Memory:
    def __init__(self, capacity: int = 20):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Capacity must be a positive integer")
        self.capacity = capacity
        self._lock = RLock()
        self._messages = deque(maxlen=capacity)

    def add(self, role: str, content: str) -> None:
        self._append(Message(role, content))

    def record(self, prompt: str, answer: str) -> None:
        self._append(Message("user", prompt), Message("assistant", answer))

    def _append(self, *messages: Message) -> None:
        with self._lock:
            self._messages.extend(messages)

    def snapshot(self) -> tuple[Message, ...]:
        with self._lock:
            return tuple(self._messages)

    def clear(self) -> None:
        with self._lock:
            self._messages.clear()


class SQLiteMemory(Memory):
    """Use one instance per conversation. Close it when done."""

    def __init__(self, path: str | Path, session: str, capacity: int = 20):
        super().__init__(capacity)
        if not isinstance(session, str) or not session.strip() or len(session) > 128:
            raise ValueError("Session ID must contain 1 to 128 characters")
        self.session = session
        if str(path) != ":memory:":
            Path(path).touch(mode=0o600, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        with self._db:
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, "
                "session TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL)"
            )
            self._db.execute("CREATE INDEX IF NOT EXISTS history ON messages(session, id)")

    def _append(self, *messages: Message) -> None:
        with self._lock, self._db:
            self._db.executemany(
                "INSERT INTO messages (session, role, content) VALUES (?, ?, ?)",
                [(self.session, m.role, m.content) for m in messages],
            )
            self._db.execute(
                "DELETE FROM messages WHERE session=? AND id NOT IN "
                "(SELECT id FROM messages WHERE session=? ORDER BY id DESC LIMIT ?)",
                (self.session, self.session, self.capacity),
            )

    def snapshot(self) -> tuple[Message, ...]:
        with self._lock:
            rows = self._db.execute(
                "SELECT role, content FROM messages WHERE session=? ORDER BY id DESC LIMIT ?",
                (self.session, self.capacity),
            ).fetchall()
        return tuple(Message(*row) for row in reversed(rows))

    def clear(self) -> None:
        with self._lock, self._db:
            self._db.execute("DELETE FROM messages WHERE session=?", (self.session,))

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
