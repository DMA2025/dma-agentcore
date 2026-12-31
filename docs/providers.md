# Provider adapters and memory

Install the official SDK for the provider you choose. Pass an authenticated client to OpenAIModel, GeminiModel or ClaudeModel from dma_agentcore.providers. Each adapter is callable and can be passed to Agent. Set credentials in your environment; never commit API keys. Provider requests may incur charges.

Memory from dma_agentcore.memory is a bounded in-process message store. It is not persistent and does not automatically inject messages into provider requests. Applications must explicitly choose which messages to send.

Provider tests use mocks, not live API calls.
