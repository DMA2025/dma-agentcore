# Local HTTP API

Install the API extra and start an offline pipeline on loopback in a POSIX shell. Run the requests in the same shell.

```sh
python -m pip install '.[api]'
export DMA_LOCAL_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
dma-agentcore serve --port 8080 &
server_pid=$!
```

After startup, check the service and make a request.

```sh
curl -fsS http://127.0.0.1:8080/health
python - <<'PY'
import json, os, urllib.request
req = urllib.request.Request("http://127.0.0.1:8080/v1/run",
    data=json.dumps({"prompt": "Sannu daga Damaturu"}).encode(),
    headers={"Content-Type": "application/json",
             "Authorization": "Bearer " + os.environ["DMA_LOCAL_TOKEN"]})
with urllib.request.urlopen(req, timeout=10) as reply:
    print(json.load(reply)["output"])  # 3 words | Sannu daga Damaturu
PY
kill "$server_pid"
unset DMA_LOCAL_TOKEN
```

`GET /health` reports process health only. `POST /v1/run` accepts one JSON object with only a nonblank string named `prompt` (8,192 characters, 32 KiB body limit). Errors return 401 for bad authorization, 413 for body size, 415 for a wrong media type, 422 for bad input or 502 for execution failure.

To host your own agent, call `dma_agentcore.api.create_app(agent, token)` with a separate random URL-safe token of at least 32 characters. Treat the service as single-user. The configured agent and its memory belong to that one user. Keep the service on loopback. Enabling `serve --live` forwards prompts to the configured gateway and may incur charges.
