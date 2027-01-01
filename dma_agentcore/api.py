"""Single-user HTTP interface. Install dma-agentcore[api] to use it."""
import logging
import secrets
import re

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError

from . import Agent, Pipeline

log = logging.getLogger(__name__)
MAX_BYTES = 32768


class RunRequest(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    prompt: str = Field(min_length=1, max_length=8192)


def create_app(agent: Agent | Pipeline, token: str) -> FastAPI:
    """Bind exactly one configured application and one local access token."""
    if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{32,}", token):
        raise ValueError("Use a separate local URL-safe token of at least 32 characters")
    app = FastAPI(title="DMA AgentCore", docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/v1/run")
    async def run(request: Request):
        given = request.headers.getlist("authorization")
        if len(given) != 1 or not secrets.compare_digest(
            given[0].encode(), ("Bearer " + token).encode()
        ):
            raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate": "Bearer"})
        if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            raise HTTPException(415, "Expected application/json")
        body = bytearray()
        async for part in request.stream():
            if len(body) + len(part) > MAX_BYTES:
                raise HTTPException(413, "Request too large")
            body.extend(part)
        try:
            data = RunRequest.model_validate_json(bytes(body))
        except ValidationError:
            raise HTTPException(422, "Send a JSON object with a non-empty prompt") from None
        try:
            answer = await run_in_threadpool(agent.run, data.prompt)
            return JSONResponse({"output": answer}, headers={"Cache-Control": "no-store"})
        except Exception:
            log.warning("Agent run failed")
            raise HTTPException(502, "Agent execution failed") from None

    return app
