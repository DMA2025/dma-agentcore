"""Agent orchestration with explicit tool permissions."""
from dataclasses import dataclass, field
from typing import Callable, Any

@dataclass
class Agent:
    model: Callable[[str], str]
    tools: dict[str, Callable[..., Any]] = field(default_factory=dict)
    allowed_tools: frozenset[str] = field(default_factory=frozenset)

    def run(self, prompt: str) -> str:
        return self.model(prompt)

    def call_tool(self, name: str, **arguments: Any) -> Any:
        if name not in self.allowed_tools:
            raise PermissionError(f"Tool not permitted: {name}")
        return self.tools[name](**arguments)

@dataclass
class Pipeline:
    agents: list[Agent]

    def run(self, prompt: str) -> str:
        for agent in self.agents:
            prompt = agent.run(prompt)
        return prompt
