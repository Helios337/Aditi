"""OpenRouter chat completions client (OpenAI-compatible endpoint).

Uses https://openrouter.ai/api/v1/chat/completions with the standard
OpenAI-style request/response shape. Vision models accept ``messages`` with
text parts and ``image_url`` parts (public URL or base64 data URI).

By default we request ``response_format`` = ``{"type": "json_object"}`` only
for models known to support it. Callers in this app gate JSON mode so free
models without structured-output support fall back to prompt-only JSON.
"""

import re

import httpx

from app.config import get_settings

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"

# Models that reliably support strict ``json_object`` structured output.
_JSON_MODE_MODELS = frozenset(
    {
        "meta-llama/llama-3.3-70b-instruct:free",
        "openai/gpt-oss-120b:free",
    }
)


def _supports_json_mode(model: str) -> bool:
    return model in _JSON_MODE_MODELS


def openrouter_chat_completion(
    *,
    model: str,
    messages: list[dict],
    temperature: float = 0.6,
    top_p: float = 0.95,
    max_tokens: int = 8192,
    json_mode: bool = False,
) -> str:
    return _complete(model=model, messages=messages, temperature=temperature, top_p=top_p,
                     max_tokens=max_tokens, json_mode=json_mode)["content"]


def openrouter_web_completion(*, model: str, messages: list[dict]) -> tuple[str, list[dict]]:
    """Let the model search the web once. Returns its reply and the pages: url, title and an excerpt."""
    # The engine is fixed, because a model's own search can cost more and cannot always be capped.
    search = {"type": "openrouter:web_search",
              "parameters": {"engine": "parallel", "mode": "fast", "max_results": 4, "max_uses": 1, "max_characters": 1500}}
    message = _complete(model=model, messages=messages, temperature=0.2, tools=[search])
    pages: dict[str, dict] = {}
    for note in message.get("annotations") or []:
        page = note.get("url_citation") or {}
        url = str(page.get("url") or "")
        if site := re.match(r"https?://(?:www\.)?([\w.-]+)", url):  # these become links on the page
            pages.setdefault(url, {"url": url, "title": f"{site[1]}: {page.get('title') or 'web page'}"[:150],
                                   "excerpt": str(page.get("content") or "")[:1500]})
    return message["content"], list(pages.values())[:4]


def _complete(
    *,
    model: str,
    messages: list[dict],
    temperature: float,
    top_p: float = 0.95,
    max_tokens: int = 8192,
    json_mode: bool = False,
    tools: list[dict] | None = None,
) -> dict:
    """Return the reply message, which always has content."""
    settings = get_settings()
    api_key = settings.openrouter_api_key
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY is not configured")

    payload: dict = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "top_p": top_p,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if json_mode and _supports_json_mode(model):
        payload["response_format"] = {"type": "json_object"}

    if tools:
        payload["tools"] = tools

    response = httpx.post(
        settings.openrouter_base_url or OPENROUTER_CHAT_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": settings.openrouter_site_url or OPENROUTER_CHAT_URL,
            "X-Title": settings.openrouter_site_name or "Aditi",
        },
        json=payload,
        timeout=120.0,
    )

    if response.status_code >= 400:
        detail = response.text[:500]
        raise RuntimeError(f"OpenRouter API error {response.status_code}: {detail}")

    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        # OpenRouter can return an empty ``choices`` array for image inputs that
        # are unreadable or filtered. Surface it as a service error so the
        # pipeline reports it cleanly instead of an opaque IndexError.
        raise RuntimeError(
            "OpenRouter API returned no choices (image content may have been filtered or undecodable)."
        )
    message = choices[0].get("message") or {}
    if not message.get("content"):
        raise RuntimeError("OpenRouter API returned an empty response")
    return message
