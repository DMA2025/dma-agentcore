"""Explicit control flow, tool permissions and optional history replay."""
import json
import logging
from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Callable

from .memory import Memory

log = logging.getLogger(__name__)


@dataclass
class Agent:
    model: Callable[[str], str] = field(repr=False)
    tools: dict[str, Callable[..., Any]] = field(default_factory=dict, repr=False)
    allowed_tools: frozenset[str] = field(default_factory=frozenset)
    memory: Memory | None = None
    include_history: bool = False
    _lock: RLock = field(default_factory=RLock, init=False, repr=False, compare=False)

    def __post_init__(self):
        if isinstance(self.allowed_tools, str):
            raise TypeError("Pass a collection of tool names")
        self.allowed_tools = frozenset(self.allowed_tools)
        self.tools = dict(self.tools)
        if self.include_history and self.memory is None:
            raise ValueError("Replay requires memory")

    def run(self, prompt: str) -> str:
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 65536:
            raise ValueError("Expected 1 to 65536 characters")
        with self._lock:
            request = prompt
            if self.memory is not None and self.include_history:
                previous = self.memory.snapshot()
                if previous:
                    history = [{"role": m.role, "content": m.content} for m in previous]
                    request = json.dumps({"history": history, "prompt": prompt}, ensure_ascii=False)
                    if len(request) > 65536:
                        raise ValueError("Reduce the history size before replay")
            answer = self.model(request)
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Expected non-empty text from the model")
            if self.memory is not None:
                self.memory.record(prompt, answer)
            log.info("Agent turn completed")
            return answer

    def call_tool(self, name: str, **arguments: Any) -> Any:
        if name not in self.allowed_tools:
            raise PermissionError("Tool not permitted")
        return self.tools[name](**arguments)


@dataclass
class Pipeline:
    agents: list[Agent]

    def run(self, prompt: str) -> str:
        for index, agent in enumerate(self.agents):
            log.info("Starting stage %d", index + 1)
            prompt = agent.run(prompt)
        return prompt
