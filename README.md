# DMA AgentCore

[![Tests](https://github.com/DMA2025/dma-agentcore/actions/workflows/tests.yml/badge.svg)](https://github.com/DMA2025/dma-agentcore/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

Build a text workflow from Python functions. Add an AI provider, keep a bounded conversation history or expose the workflow to another local program. The core runs on Python 3.10+ with the standard library.

## Try an AI agent without an API key

[Open the AgentCore notebook in Google Colab](https://colab.research.google.com/github/DMA2025/dma-agentcore/blob/main/examples/AgentCore.ipynb). Select **Runtime → Run all**, then enter a question and tap **Send**. The notebook uses a pinned Qwen2.5-1.5B-Instruct model. Each question is independent. Your text stays in the notebook runtime. Use non-sensitive prompts and check answers.

To run on a computer with Python 3.12 and a CPU, use the current repository checkout in a virtual environment.

```sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
python -m pip install . transformers==4.57.6
python examples/local_qwen.py --verify
python examples/local_qwen.py --offline
```

The first run downloads about 3 GB of model data. The second uses the local cache. Type /exit to leave. For the local API, install the API extra and create a separate token as in the [HTTP guide](docs/api.md). Start it with `python examples/local_qwen.py --offline --serve`. The model uses up to 2,048 input tokens and generates up to 128 new tokens. The local model is independent of AnyLLM and does not use its balance.

## Try it offline

```sh
git clone https://github.com/DMA2025/dma-agentcore.git
cd dma-agentcore
python -m venv .venv
. .venv/bin/activate
python -m pip install .
dma-agentcore demo
python examples/triage.py
```

The demo prints `3 words | Sannu daga Damaturu`. The second example routes a Hausa support request to `Account support`. Both use local rules and make zero model requests. On Windows, activate the environment with `.venv\Scripts\Activate.ps1`.

## Compose a workflow

```python
from dma_agentcore import Agent, Pipeline, SQLiteMemory

normalize = Agent(lambda text: " ".join(text.split()))
with SQLiteMemory("tickets.sqlite", session="demo", capacity=10) as history:
    classify = Agent(
        lambda text: "access" if "login" in text.lower() else "general",
        memory=history,
    )
    route = Pipeline([normalize, classify])
    print(route.run(" Login   problem "))   # access
    print(history.snapshot()[-1].content)    # access
```

A model is any synchronous callable that takes and returns text. A pipeline feeds each result into the next stage. The application explicitly invokes allowed tools. The model cannot run them by printing a tool name.

| Task | Starting point |
| --- | --- |
| Use memory, replay history or grant tool access | [Python guide](docs/quickstart.md) |
| Connect OpenAI, Gemini or Claude | [SDK examples](docs/providers.md) |
| Start the authenticated local service | [HTTP guide](docs/api.md) |
| Check an external gateway | [Experimental gateway](docs/gateway.md) |
| Help improve AgentCore | [Contributing](CONTRIBUTING.md) |

## What has been tested

Tests cover the core, disk storage, HTTP requests, simulated SDK calls and recorded-format examples of successful and failed gateway responses. Cloud access depends on your provider. **AnyLLM is experimental.** The project does not claim a verified live model response or include API credits. The CI test suite uses no provider credentials.

Maintained by DMA DIGITAL SERVICE LTD. [Apache License 2.0](LICENSE).
