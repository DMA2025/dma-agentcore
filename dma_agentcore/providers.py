"""Adapters for user-supplied official SDK clients."""
from dataclasses import dataclass
from typing import Any

@dataclass
class OpenAIModel:
    client: Any
    model: str
    def __call__(self, prompt: str) -> str:
        response = self.client.responses.create(model=self.model, input=prompt)
        return response.output_text

@dataclass
class GeminiModel:
    client: Any
    model: str
    def __call__(self, prompt: str) -> str:
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        return response.text or ""

@dataclass
class ClaudeModel:
    client: Any
    model: str
    max_tokens: int = 1024
    def __call__(self, prompt: str) -> str:
        response = self.client.messages.create(model=self.model, max_tokens=self.max_tokens, messages=[{"role": "user", "content": prompt}])
        return "".join(block.text for block in response.content if block.type == "text")
