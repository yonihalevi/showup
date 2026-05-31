"""Real LLM implementations for StructureGraph.

GeminiStructureLLM  — Google Gemini Flash via google-genai
OllamaStructureLLM  — Ollama local or cloud via ollama Python client

Both use the same async decide() interface as FakeStructureLLM.
Switching is done via STRUCTURE_LLM env var in get_structure_llm() (graph.py).

Configuration (via .env / Settings):
    # Gemini
    GEMINI_API_KEY   required
    GEMINI_MODEL     optional, default: gemini-2.0-flash-lite

    # Ollama
    OLLAMA_HOST      optional, default: http://localhost:11434
                     set to https://ollama.com for cloud
    OLLAMA_API_KEY   required for cloud, omit for local
    OLLAMA_MODEL     optional, default: ministral-3:8b
"""

import asyncio
import json
import os
import re
from pathlib import Path

from showup.agents.structure.fake_llms import StructureDecision

_STRUCTURE_PROMPTS = Path(__file__).parent / "prompts"
_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL)


def _load_prompt(name: str) -> str:
    return (_STRUCTURE_PROMPTS / name).read_text(encoding="utf-8").strip()


def _format_thread(messages: list) -> str:
    """Format a list of NormalizedMessage into a readable thread string."""
    parts = []
    for msg in messages:
        parts.append(f"From: {msg.sender_email}")
        if msg.subject:
            parts.append(f"Subject: {msg.subject}")
        if msg.body_preview:
            parts.append(msg.body_preview)
        parts.append("")
    return "\n".join(parts).strip()


def _strip_fences(raw: str) -> str:
    """Strip markdown code fences some models wrap JSON in."""
    m = _FENCE_RE.match(raw.strip())
    return m.group(1) if m else raw


def _parse_decision(raw: str) -> StructureDecision:
    """Parse a JSON string into a StructureDecision, raising ValueError on bad output."""
    try:
        data = json.loads(_strip_fences(raw))
        return StructureDecision(
            topic_label=str(data["topic_label"]),
            action_category=str(data["action_category"]),
            urgency_score=int(data["urgency_score"]),
        )
    except (KeyError, ValueError, json.JSONDecodeError) as e:
        raise ValueError(f"LLM returned invalid decision JSON: {raw!r}") from e


# ─── Gemini ───────────────────────────────────────────────────────────────────

_GEMINI_RETRY_AFTER_RE = re.compile(r"retry in (\d+(?:\.\d+)?)s")
_GEMINI_MAX_RETRIES = 3


class GeminiStructureLLM:
    """StructureGraph LLM backed by Google Gemini Flash."""

    def __init__(self, model: str | None = None) -> None:
        from google import genai  # lazy import — only required when this backend is used

        self._client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self._model = model or os.environ.get("GEMINI_MODEL", "gemini-2.0-flash-lite")
        self._system = _load_prompt("system.md")
        self._user_template = _load_prompt("decide.md")

    async def decide(self, messages: list) -> StructureDecision:
        from google.genai import types  # lazy import
        from google.genai.errors import ClientError

        thread = _format_thread(messages)
        user_prompt = self._user_template.format(thread=thread)

        for attempt in range(_GEMINI_MAX_RETRIES):
            try:
                response = await self._client.aio.models.generate_content(
                    model=self._model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=self._system,
                        response_mime_type="application/json",
                    ),
                )
                return _parse_decision(response.text)  # pyright: ignore[reportArgumentType]
            except ClientError as e:
                if e.code != 429 or attempt == _GEMINI_MAX_RETRIES - 1:
                    raise
                # Parse suggested retry delay from error message, default 30s
                m = _GEMINI_RETRY_AFTER_RE.search(str(e))
                delay = float(m.group(1)) + 1 if m else 30.0
                await asyncio.sleep(delay)

        raise RuntimeError("unreachable")  # pragma: no cover


# ─── Ollama ───────────────────────────────────────────────────────────────────


class OllamaStructureLLM:
    """StructureGraph LLM backed by Ollama (local or cloud).

    For cloud: set OLLAMA_HOST=https://ollama.com and OLLAMA_API_KEY.
    For local: omit both (defaults to http://localhost:11434).
    """

    def __init__(self, model: str | None = None) -> None:
        import ollama  # lazy import — only required when this backend is used

        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        api_key = os.environ.get("OLLAMA_API_KEY", "")
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

        self._client = ollama.AsyncClient(host=host, headers=headers)
        self._model = model or os.environ.get("OLLAMA_MODEL", "ministral-3:8b")
        self._system = _load_prompt("system.md")
        self._user_template = _load_prompt("decide.md")

    async def decide(self, messages: list) -> StructureDecision:
        thread = _format_thread(messages)
        user_prompt = self._user_template.format(thread=thread)

        response = await self._client.chat(
            model=self._model,
            messages=[
                {"role": "system", "content": self._system},
                {"role": "user", "content": user_prompt},
            ],
            format="json",
        )
        return _parse_decision(response.message.content)  # pyright: ignore[reportArgumentType]
