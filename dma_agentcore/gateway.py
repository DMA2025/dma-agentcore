"""Explicitly configured OpenAI-compatible gateway adapter."""
import os
from urllib.parse import urlsplit

def gateway_model(base_url: str, model: str, *, key_env: str = "ANYLLM_API_KEY"):
    """Return a callable adapter. Only use a verified provider endpoint."""
    from .providers import OpenAIModel
    url = urlsplit(base_url)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError("A verified HTTPS API base URL is required")
    key = os.environ.get(key_env)
    if not key:
        raise RuntimeError(f"Missing environment variable: {key_env}")
    from openai import OpenAI
    return OpenAIModel(OpenAI(api_key=key, base_url=base_url, timeout=30, max_retries=0), model)
