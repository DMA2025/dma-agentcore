# Experimental gateway

Start with `dma-agentcore check`. This checks the URL shape offline. It does not verify authentication, connectivity, billing or model availability.

## AnyLLM

The [Linux setup guide](https://anyllm.pro/docs) provides different client settings. OpenCode uses `https://anyllm.pro/v1`. The Codex-specific base is `https://anyllm.pro/backend-api/codex`. The latter did not return a completed model reply during integration testing. Do not infer Python support from a working sign-in, a model label, or HTTP 200 with an HTML body.

Use a secret manager to supply `ANYLLM_API_KEY` and set `ANYLLM_MODEL` to your provider's exact ID. The default ID is `gpt-6.3-astra`. Select a protocol your provider confirms for that model. The following commands are alternatives. Each live check sends one short prompt and requests at most 32 output tokens. Providers set the billing rules.

```sh
dma-agentcore check --live --protocol responses
dma-agentcore check --live --protocol chat
```

A check requires a completed response with exactly `OK` after trimming whitespace. To submit your own non-sensitive prompt once a check succeeds, run `printf 'Write a greeting' | dma-agentcore run --live --limit 128`. Supply the same protocol that passed your check.

Responses mode posts to `/responses`, requests streaming and disabled storage, and accepts completed JSON or a final SSE response. Chat mode posts to `/chat/completions` and requires a complete text choice with a stop finish reason. Requests use a 30-second socket timeout, reject redirects and limit the response to 2 MiB. There are no automatic retries or model substitutions.

For another compatible provider use
`gateway_model("https://provider.example/v1", "model-id", key_env="PROVIDER_KEY", protocol="responses")`
from `dma_agentcore.gateway`. Only trusted application configuration should select the URL and secret name.

## Troubleshooting

- A 401 or 403 requires checking key permissions and the provider's client policy. Never send a secret to support.
- A 404 or an HTML response can mean that the route is unavailable to that client. Confirm the base URL and protocol with the provider before retrying.
- A missing final event, empty reply, truncated output or error status fails the check.
- The optional GitHub model listing and live check run manually on the main branch. The live workflow also requires a checked confirmation box. Never share logs containing credentials.
