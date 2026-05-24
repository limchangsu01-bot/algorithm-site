"""Single entry point for all LLM calls.

Everything routes through `chat()` / `chat_json()`. To swap providers
later, change LLM_MODEL_* in .env — no code changes needed.
"""
from __future__ import annotations

import json
import os
from typing import Any

from litellm import acompletion


class LLMError(RuntimeError):
    pass


def _model(heavy: bool) -> str:
    key = "LLM_MODEL_HEAVY" if heavy else "LLM_MODEL_LIGHT"
    value = os.environ.get(key)
    if not value:
        raise LLMError(f"{key} not set in environment (.env)")
    return value


async def chat(prompt: str, *, heavy: bool = False, system: str | None = None) -> str:
    """Plain text response."""
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = await acompletion(model=_model(heavy), messages=messages)
    return response["choices"][0]["message"]["content"]


async def chat_json(
    prompt: str,
    *,
    heavy: bool = False,
    system: str | None = None,
) -> dict[str, Any]:
    """Force JSON response. Gemini understands response_format hints
    when we ask for JSON explicitly in the prompt."""
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = await acompletion(
        model=_model(heavy),
        messages=messages,
        response_format={"type": "json_object"},
    )
    raw = response["choices"][0]["message"]["content"]
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise LLMError(f"Model did not return valid JSON: {raw[:200]}") from e
