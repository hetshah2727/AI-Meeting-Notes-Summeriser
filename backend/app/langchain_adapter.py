from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class LCResult:
    summary: str
    key_points: list[str]
    decisions: list[str]
    action_items: list[dict]
    deadlines: list[str]
    follow_up_email: dict


class LangChainGeminiClient:
    """Adapter that uses LangChain to call Gemini (when available).

    This class is a lightweight adapter. It only imports LangChain when
    actually instantiated so environments without LangChain keep working.
    """

    def __init__(self, model: str | None = None, **kwargs: Any) -> None:
        try:
            # ChatGooglePalm exists in some LangChain versions
            from langchain.chat_models import ChatGooglePalm
        except Exception as exc:  # pragma: no cover - optional dependency
            raise RuntimeError("langchain ChatGooglePalm not available; install langchain and google client: " + str(exc))

        # model selection is up to the environment; allow override
        self.model = model or "gemini-proto"
        self._client = ChatGooglePalm(model=self.model, **kwargs)

    def generate_structured_notes(self, transcript: str) -> LCResult:
        prompt = (
            "You are an assistant that reads meeting transcripts and returns a JSON object with keys:"
            " summary (string), key_points (list of strings), decisions (list of strings), action_items (list of {person, task, deadline, status}),"
            " deadlines (list of strings), follow_up_email ({subject, body}).\n\nTranscript:\n" + transcript
        )

        resp = self._client.generate([{"role": "user", "content": prompt}])
        # LangChain chat models usually provide a .generations or .generations[0].text; adapt flexibly
        content = None
        try:
            # Try common shapes
            content = resp.generations[0][0].text  # type: ignore[attr-defined]
        except Exception:
            try:
                content = resp.generations[0].text  # type: ignore[attr-defined]
            except Exception:
                # Fall back to string conversion
                content = str(resp)

        import json

        try:
            payload = json.loads(content)
        except Exception:
            raise RuntimeError("Gemini/LangChain response was not valid JSON; consider adjusting the prompt to emit JSON")

        return LCResult(
            summary=payload.get("summary", ""),
            key_points=payload.get("key_points", []),
            decisions=payload.get("decisions", []),
            action_items=payload.get("action_items", []),
            deadlines=payload.get("deadlines", []),
            follow_up_email=payload.get("follow_up_email", {"subject": "", "body": ""}),
        )
