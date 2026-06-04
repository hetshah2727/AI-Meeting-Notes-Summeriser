from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TranscriptRequest(BaseModel):
    transcript: str = Field(min_length=1, description="Raw meeting transcript")
    title: str | None = Field(default=None, description="Optional meeting title")


class ActionItem(BaseModel):
    person: str | None = None
    task: str
    deadline: str | None = None
    status: str = "open"


class EmailDraft(BaseModel):
    subject: str
    body: str


class MeetingNotesResponse(BaseModel):
    id: UUID | None = None
    title: str | None = None
    created_at: datetime | None = None
    source_type: str = "transcript"
    cleaned_transcript: str
    summary: str
    key_points: list[str]
    decisions: list[str]
    action_items: list[ActionItem]
    deadlines: list[str]
    follow_up_email: EmailDraft


class MeetingListItem(BaseModel):
    id: UUID
    title: str | None = None
    summary: str
    created_at: datetime | None = None

