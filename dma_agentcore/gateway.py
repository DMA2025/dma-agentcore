"""Minimal synchronous Responses client. No redirects or automatic retries."""
import http.client
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlsplit

ANYLLM = "https://anyllm.pro/v1"
ANYLLM_CODEX = "https://anyllm.pro/backend-api/codex"
MAX_BODY = 2 * 1024 * 1024


class GatewayError(RuntimeError):
    """Public, fixed-vocabulary diagnostics. Never include the response body."""


def validate_url(url: str) -> str:
    if not isinstance(url, str) or not re.fullmatch(
        r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?(?:/[\w.-]+)*/?", url, re.ASCII
    ):
        raise ValueError("Expected an HTTPS base URL with a hostname and optional path")
    parsed = urlsplit(url)
    if parsed.port == 0 or set(parsed.path.split("/")) & {".", ".."}:
        raise ValueError("Invalid port or path")
    return url.rstrip("/")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _reject(code, body):
    # Match fixed phrases only. Never echo remote error text or headers.
    phrases = (
        "invalid api key", "invalid_api_key", "model_not_found", "insufficient_quota",
        "unsupported_country", "country is not supported", "region not supported",
        "cloudflare", "ip address", "network policy", "user-agent", "user agent",
        "client not allowed", "unsupported client", "codex cli", "blocked",
        "proxy", "firewall", "required header", "access denied", "forbidden",
        "unsupported parameter", "max_output_tokens", "stream must be set",
        "instructions are required", "account disabled", "rate limit",
    )
    message = body.decode(errors="replace").lower()
    matches = ", ".join(word for word in phrases if word in message)
    return GatewayError(f"HTTP {code} ({matches or 'request rejected'})")


def _decode(body, mime):
    if mime == "application/json":
        result = json.loads(body)
    elif mime == "text/event-stream":
        result = None
        for block in body.decode().replace("\r\n", "\n").split("\n\n"):
            payload = "\n".join(line[5:].lstrip() for line in block.split("\n")
                                if line.startswith("data:"))
            if not payload or payload == "[DONE]":
                continue
            event = json.loads(payload)
            if not isinstance(event, dict):
                raise GatewayError("Malformed event")
            kind = event.get("type")
            if kind in {"response.failed", "response.incomplete", "error"}:
                raise GatewayError("Gateway did not complete the response")
            if kind == "response.completed":
                result = event.get("response")
    else:
        raise GatewayError("Expected JSON or a Responses event stream")
    if not isinstance(result, dict) or result.get("status") != "completed":
        raise GatewayError("Missing completed response")
    output = result.get("output")
    if not isinstance(output, list):
        raise GatewayError("Missing output")
    parts = []
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        content = item.get("content")
        if not isinstance(content, list):
            raise GatewayError("Invalid message")
        for part in content:
            if isinstance(part, dict) and part.get("type") == "output_text":
                if isinstance(part.get("text"), str):
                    parts.append(part["text"])
    answer = "".join(parts)
    if not answer.strip():
        raise GatewayError("Empty text response")
    return answer


@dataclass(frozen=True)
class _Gateway:
    url: str
    model: str
    limit: int
    protocol: str
    key: str = field(repr=False)

    def __call__(self, prompt: str) -> str:
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 65536:
            raise ValueError("Expected 1 to 65536 characters")
        payload = {
            "model": self.model, "store": False, "stream": True,
            "instructions": "Answer the user concisely.",
            "input": [{"role": "user", "type": "message",
                       "content": [{"type": "input_text", "text": prompt}]}],
            "max_output_tokens": self.limit,
        }
        route = "/responses"
        if self.protocol == "chat":
            route = "/chat/completions"
            payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                       "max_completion_tokens": self.limit, "stream": False}
        request = urllib.request.Request(
            self.url + route, data=json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json",
                     "Accept": "text/event-stream, application/json", "User-Agent": "DMA-AgentCore/1.0"},
        )
        try:
            with urllib.request.build_opener(_NoRedirect()).open(request, timeout=30) as r:
                body = r.read(MAX_BODY + 1)
                if len(body) > MAX_BODY:
                    raise GatewayError("Response too large")
                mime = r.headers.get_content_type()
                if self.protocol == "chat":
                    return _decode_chat(body, mime)
                return _decode(body, mime)
        except urllib.error.HTTPError as error:
            try:
                with error:
                    failure = _reject(error.code, error.read(16384))
            except (OSError, http.client.HTTPException):
                failure = GatewayError(f"HTTP {error.code}")
            raise failure from None
        except (OSError, ValueError, RecursionError, http.client.HTTPException):
            raise GatewayError("Transport or response format error") from None


def _decode_chat(body, mime):
    if mime != "application/json":
        raise GatewayError("Expected chat JSON")
    try:
        choice = json.loads(body)["choices"][0]
        if choice["finish_reason"] != "stop":
            raise GatewayError("Incomplete chat reply")
        answer = choice["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise GatewayError("Malformed chat response") from None
    if not isinstance(answer, str) or not answer.strip():
        raise GatewayError("Empty chat response")
    return answer


def gateway_model(base_url: str, model: str, *, key_env: str = "ANYLLM_API_KEY",
                  max_output_tokens: int = 1024, protocol: str = "responses"):
    """Construct a client for a trusted endpoint configured by the application."""
    url = validate_url(base_url)
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Model name required")
    if type(max_output_tokens) is not int or not 16 <= max_output_tokens <= 8192:
        raise ValueError("Expected an output limit from 16 to 8192")
    if protocol not in ("chat", "responses"):
        raise ValueError("Expected chat or responses")
    key = os.environ.get(key_env)
    if not key:
        raise RuntimeError("Missing gateway credential")
    if key_env == "ANYLLM_API_KEY" and url not in (ANYLLM, ANYLLM_CODEX):
        raise ValueError("AnyLLM credentials require an approved AnyLLM endpoint")
    if not re.fullmatch(r"[!-~]+", key) or '"' in key or "'" in key:
        raise ValueError("Invalid credential format")
    return _Gateway(url, model.strip(), max_output_tokens, protocol, key)
