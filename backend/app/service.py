from __future__ import annotations

import re
from dataclasses import dataclass

from .schemas import ActionItem, EmailDraft, MeetingNotesResponse
from .settings import get_settings

try:  # optional LLM integration
    from .llm import LLMClient
except Exception:  # pragma: no cover - optional
    LLMClient = None


_FILLER_PATTERNS = [
    r"\buh+\b",
    r"\bum+\b",
    r"\berm+\b",
    r"\bactually\b",
    r"\byou know\b",
    r"\blike\b",
]

_DECISION_HINTS = ("decided", "agree", "agreed", "will move", "approved", "confirmed", "finalized")

_DEADLINE_PATTERN = re.compile(
    r"\b(?:by|before|on|next)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"today|tomorrow|this week|next week|next month|[A-Z][a-z]+(?:\s+\d{1,2})?)\b",
    re.IGNORECASE,
)


def _collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_transcript(transcript: str) -> str:
    cleaned = transcript
    for pattern in _FILLER_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+([,.!?;:])", r"\1", cleaned)
    cleaned = re.sub(r"([,.!?;:])([A-Za-z])", r"\1 \2", cleaned)
    return _collapse_whitespace(cleaned)


def _split_sentences(text: str) -> list[str]:
    chunks = re.split(r"(?<=[.!?])\s+", text)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def extract_key_points(clean_text: str, max_points: int = 5) -> list[str]:
    sentences = _split_sentences(clean_text)
    if not sentences:
        return []

    points: list[str] = []
    for sentence in sentences:
        if sentence not in points:
            points.append(sentence)
        if len(points) >= max_points:
            break
    return points


def extract_decisions(clean_text: str) -> list[str]:
    sentences = _split_sentences(clean_text)
    decisions = [sentence for sentence in sentences if any(hint in sentence.lower() for hint in _DECISION_HINTS)]
    if decisions:
        return decisions
    return extract_key_points(clean_text, max_points=2)


def extract_deadlines(clean_text: str) -> list[str]:
    return sorted(set(match.group(0) for match in _DEADLINE_PATTERN.finditer(clean_text)))


def extract_action_items(clean_text: str) -> list[ActionItem]:
    sentences = _split_sentences(clean_text)
    items: list[ActionItem] = []

    assignment_pattern = re.compile(
        r"^(?P<person>[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+"
        r"(?P<verb>will|is going to|needs to|should)\s+"
        r"(?P<task>.+?)(?:\s+(?:by|before|on)\s+(?P<deadline>.+))?$",
        re.IGNORECASE,
    )

    bullet_pattern = re.compile(
        r"^(?P<person>[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)[:\-]\s+(?P<task>.+?)(?:\s+(?:by|before|on)\s+(?P<deadline>.+))?$",
        re.IGNORECASE,
    )

    for sentence in sentences:
        candidate = sentence.strip("-• ")
        assignment_match = assignment_pattern.match(candidate)
        bullet_match = bullet_pattern.match(candidate)

        match = assignment_match or bullet_match
        if not match:
            continue

        data = match.groupdict()
        person = data.get("person")
        task = data.get("task", "").strip().rstrip(".")
        deadline = data.get("deadline")
        if person and task:
            items.append(
                ActionItem(
                    person=person.strip(),
                    task=task,
                    deadline=deadline.strip().rstrip(".") if deadline else None,
                )
            )

    if items:
        return items

    for sentence in sentences:
        lower = sentence.lower()
        if any(trigger in lower for trigger in ("follow up", "implement", "review", "send", "finish", "prepare")):
            items.append(ActionItem(task=sentence.rstrip("."), deadline=None))
    return items


def build_summary(clean_text: str, key_points: list[str]) -> str:
    if not clean_text:
        return "No meeting content was provided."
    if not key_points:
        return clean_text

    lead = key_points[0].rstrip(".")
    remainder = " ".join(point.rstrip(".") for point in key_points[1:3])

    paragraphs = [f"This meeting focused on {lead.lower()}."]
    if remainder:
        paragraphs.append(f"Additional discussion covered {remainder.lower()}.")
    return "\n\n".join(paragraphs)


def build_email(action_items: list[ActionItem], summary: str) -> EmailDraft:
    subject = "Meeting Follow-Up"
    lines = [
        "Dear Team,",
        "",
        "Thank you for attending the meeting.",
        "",
        "Summary:",
        summary,
        "",
    ]

    if action_items:
        lines.append("Action Items:")
        for item in action_items:
            owner = item.person or "Unassigned"
            deadline = f" (due {item.deadline})" if item.deadline else ""
            lines.append(f"- {owner}: {item.task}{deadline}")
        lines.append("")

    lines.extend([
        "Please reply if anything needs clarification.",
        "",
        "Best regards,",
        "MeetMind AI",
    ])

    return EmailDraft(subject=subject, body="\n".join(lines))


@dataclass(slots=True)
class MeetingNotesService:
    def process(self, transcript: str) -> MeetingNotesResponse:
        settings = get_settings()

        if settings.use_llm and LLMClient is not None:
            try:
                client = LLMClient()
                result = client.generate_structured_notes(transcript)
                # map LLMResult to MeetingNotesResponse
                action_items = [
                    ActionItem(person=item.get("person"), task=item.get("task"), deadline=item.get("deadline"), status=item.get("status", "open"))
                    for item in (result.action_items or [])
                ]
                return MeetingNotesResponse(
                    cleaned_transcript=clean_transcript(transcript),
                    summary=result.summary,
                    key_points=result.key_points,
                    decisions=result.decisions,
                    action_items=action_items,
                    deadlines=result.deadlines,
                    follow_up_email=EmailDraft(subject=result.follow_up_email.get("subject", ""), body=result.follow_up_email.get("body", "")),
                )
            except Exception:
                # fallback to heuristics on any LLM error
                pass

        cleaned_transcript = clean_transcript(transcript)
        key_points = extract_key_points(cleaned_transcript)
        decisions = extract_decisions(cleaned_transcript)
        action_items = extract_action_items(cleaned_transcript)
        deadlines = extract_deadlines(cleaned_transcript)
        summary = build_summary(cleaned_transcript, key_points)
        follow_up_email = build_email(action_items, summary)

        return MeetingNotesResponse(
            cleaned_transcript=cleaned_transcript,
            summary=summary,
            key_points=key_points,
            decisions=decisions,
            action_items=action_items,
            deadlines=deadlines,
            follow_up_email=follow_up_email,
        )

