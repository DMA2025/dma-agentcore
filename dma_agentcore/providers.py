"""Adapters for user-supplied synchronous SDK clients."""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class OpenAIModel:
    client: Any = field(repr=False)
    model: str

    def __call__(self, prompt: str) -> str:
        return self.client.responses.create(model=self.model, input=prompt).output_text


@dataclass
class GeminiModel:
    client: Any = field(repr=False)
    model: str

    def __call__(self, prompt: str) -> str:
        result = self.client.models.generate_content(model=self.model, contents=prompt)
        return result.text or ""


@dataclass
class ClaudeModel:
    client: Any = field(repr=False)
    model: str
    max_tokens: int = 1024

    def __call__(self, prompt: str) -> str:
        result = self.client.messages.create(
            model=self.model, max_tokens=self.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in result.content if block.type == "text")
