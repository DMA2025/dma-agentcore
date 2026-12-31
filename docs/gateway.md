# Third-party gateways (experimental)

Install the official Python OpenAI SDK separately. Configure a verified HTTPS API base URL from your provider documentation and store a fresh API key in the ANYLLM_API_KEY environment variable using a secret manager. Never commit credentials.

The gateway_model factory in dma_agentcore.gateway supports endpoints implementing the OpenAI Responses API. AnyLLM compatibility, endpoint, model availability and billing have not been verified. Do not send sensitive data or execute remote installers. Test with a harmless short prompt only after verifying provider terms and endpoint ownership.

This adapter does not increase ChatGPT account limits.
