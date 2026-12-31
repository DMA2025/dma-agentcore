# Quickstart

Requires Python 3.10+. Clone the repository and run `python -m pip install .`.

```python
from dma_agentcore import Agent, Pipeline
agent = Agent(lambda prompt: prompt.upper())
print(Pipeline([agent]).run("hello"))
```

The model callable can wrap a provider SDK. No provider integration is bundled yet.
Tools require an explicit allowlist. This is not a sandbox: only register trusted callables.

Run tests with `python -m unittest discover -s tests -v`.
