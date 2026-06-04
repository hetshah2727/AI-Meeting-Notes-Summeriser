from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from .settings import get_settings
from importlib import import_module


@dataclass
class LLMResult:
    summary: str
    key_points: list[str]
    decisions: list[str]
    action_items: list[dict]
    deadlines: list[str]
    follow_up_email: dict


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = (self.settings.llm_provider or "openai").lower()
        # Support multiple providers; prefer OpenAI by default
        if self.provider == "openai":
            try:
                import openai

                openai.api_key = self.settings.openai_api_key
                self._openai = openai
            except Exception as exc:  # pragma: no cover - depends on environment
                raise RuntimeError("OpenAI SDK not available or not configured: " + str(exc))

        elif self.provider in {"gemini", "langchain_gemini", "langchain"}:
            # Lazy import of LangChain adapter; may raise a helpful error
            try:
                mod = import_module(".langchain_adapter", package="backend.app")
                self._lc = getattr(mod, "LangChainGeminiClient")()
            except Exception as exc:  # pragma: no cover - optional
                raise RuntimeError("LangChain/Gemini adapter not available: " + str(exc))

        else:
            raise RuntimeError(f"LLM provider '{self.provider}' is not supported in this scaffold")

    def parse_response(self, content: str) -> LLMResult:
        try:
            payload = json.loads(content)
            return LLMResult(
                summary=payload.get("summary", ""),
                key_points=payload.get("key_points", []),
                decisions=payload.get("decisions", []),
                action_items=payload.get("action_items", []),
                deadlines=payload.get("deadlines", []),
                follow_up_email=payload.get("follow_up_email", {"subject": "", "body": ""}),
            )
        except Exception:
            raise RuntimeError("Failed to parse LLM output; expected JSON payload")

    def generate_structured_notes(self, transcript: str) -> LLMResult:
        if self.provider == "openai":
            prompt = (
                "You are a meeting summarization assistant. Given the meeting transcript, return a JSON object with keys:"
                " summary (string), key_points (list of strings), decisions (list of strings), action_items (list of {person, task, deadline, status}),"
                " deadlines (list of strings), follow_up_email ({subject, body}).\n\nTranscript:\n" + transcript
            )
            resp = self._openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=800,
            )
            content = resp.choices[0].message.content
            return self.parse_response(content)

        if self.provider in {"gemini", "langchain_gemini", "langchain"}:
            # use LangChain adapter's result mapping
            lcres = self._lc.generate_structured_notes(transcript)
            return LLMResult(
                summary=lcres.summary,
                key_points=lcres.key_points,
                decisions=lcres.decisions,
                action_items=lcres.action_items,
                deadlines=lcres.deadlines,
                follow_up_email=lcres.follow_up_email,
            )

        raise RuntimeError("Unsupported provider")
