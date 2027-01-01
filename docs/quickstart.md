# Python guide

Install from a checkout with `python -m pip install .`. The offline example in [triage.py](../examples/triage.py) classifies English and Hausa support tickets.

## Allow a tool

```python
from dma_agentcore import Agent

agent = Agent(str.strip, tools={"count": lambda text: len(text.split())},
              allowed_tools=frozenset({"count"}))
words = agent.call_tool("count", text=agent.run("  A short request  "))
assert words == 3
```

A missing permission raises `PermissionError`. A permitted but unregistered name raises `KeyError`. Register trusted functions only. Validate their arguments in application code. Model output never triggers a call on its own.

## Remember a turn

```python
from dma_agentcore import Agent, Memory

memory = Memory(capacity=4)
assistant = Agent(str.upper, memory=memory)
assistant.run("hello")
assert [m.role for m in memory.snapshot()] == ["user", "assistant"]
memory.clear()
```

Capacity counts messages. Use even capacities for pairs. A successful turn appends the prompt and answer together. A failed stage stops a pipeline, and earlier completed stages keep their history. In-memory storage lasts for the lifetime of its object. Open `SQLiteMemory(path, session, capacity)` in a context manager to retain messages across restarts. Use a separate session and agent for each conversation. Coordinate requests through the same agent to serialize turns.

By default history stays local. Set `include_history=True` with a memory store to send prior messages to the model as a JSON string containing `history` and `prompt` after the first turn. This is plain text context, with no special system privileges. Inputs including replay are bounded at 65,536 characters. Truncate or clear old context when needed.

Use `--verbose` for stage and completion logs. The Python library logs through `dma_agentcore.core`. Configure handlers in the host application.
