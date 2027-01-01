# DMA AgentCore 1.0.0

- Run synchronous Python agents and sequential pipelines with explicitly allowed tools.
- Keep bounded conversations in memory or SQLite with optional history replay.
- Try a bilingual ticket routing example and an offline command line demo.
- Serve a single-user HTTP API on loopback with a separate bearer token.
- Use SDK adapters for OpenAI, Google Gemini and Anthropic Claude.
- Test Responses and Chat Completions transports with simulated replies. AnyLLM live access remains experimental and unconfirmed.

## Upgrading from 0.1.0

Agents now reject empty prompts and empty model responses. The gateway uses the Python standard library. The default AnyLLM base is now /v1. If using a different gateway, explicitly select its own environment variable with key_env. Existing SDK adapters accept the same client and model arguments.
