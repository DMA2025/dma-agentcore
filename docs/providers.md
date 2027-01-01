# SDK adapters

Choose one extra and put credentials in the environment expected by that provider. Set `MODEL_ID` to a supported model for your account. These synchronous examples send real requests and may consume credits.

## OpenAI

Install with `python -m pip install '.[openai]'` and configure `OPENAI_API_KEY`.

```python
import os
from openai import OpenAI
from dma_agentcore import Agent
from dma_agentcore.providers import OpenAIModel

client = OpenAI(timeout=30, max_retries=0)
agent = Agent(OpenAIModel(client, os.environ["MODEL_ID"]))
print(agent.run("Summarize the purpose of a unit test in one sentence."))
```

## Gemini

Install with `python -m pip install '.[gemini]'` and configure `GEMINI_API_KEY`.

```python
import os
from google import genai
from dma_agentcore import Agent
from dma_agentcore.providers import GeminiModel

agent = Agent(GeminiModel(genai.Client(), os.environ["MODEL_ID"]))
print(agent.run("Write a one-line greeting in Hausa."))
```

## Claude

Install with `python -m pip install '.[claude]'` and configure `ANTHROPIC_API_KEY`.

```python
import os
from anthropic import Anthropic
from dma_agentcore import Agent
from dma_agentcore.providers import ClaudeModel

client = Anthropic(timeout=30, max_retries=0)
agent = Agent(ClaudeModel(client, os.environ["MODEL_ID"], max_tokens=128))
print(agent.run("Explain what a pipeline does in one sentence."))
```

SDK clients control storage, retries and timeouts. Review their settings before sending sensitive information. The CLI gateway uses a separate credential and transport.
