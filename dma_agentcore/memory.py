"""Bounded, in-process conversation memory."""
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True)
class Message:
    role: str
    content: str

class Memory:
    def __init__(self, capacity: int = 20):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._messages = deque(maxlen=capacity)

    def add(self, role: str, content: str) -> None:
        if role not in {"user", "assistant", "system"}:
            raise ValueError("invalid role")
        self._messages.append(Message(role, content))

    def snapshot(self) -> tuple[Message, ...]:
        return tuple(self._messages)

    def clear(self) -> None:
        self._messages.clear()
