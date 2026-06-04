from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, get_optional_session
from .repository import create_tables, get_meeting, list_meetings, meeting_to_list_item, meeting_to_response, save_meeting
from .schemas import MeetingListItem, MeetingNotesResponse, TranscriptRequest
from .settings import get_settings
from .service import MeetingNotesService
import shutil
from pathlib import Path
import importlib.util
from fastapi import File, UploadFile


app = FastAPI(title="MeetMind AI API", version="0.1.0")
settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = MeetingNotesService()


@app.on_event("startup")
def startup() -> None:
    if engine is not None and settings.auto_create_tables:
        create_tables(engine)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "database": "connected" if engine is not None else "disabled"}


@app.post("/summary")
def generate_summary(payload: TranscriptRequest) -> dict[str, str]:
    result = service.process(payload.transcript)
    return {"summary": result.summary}


@app.post("/actions")
def generate_actions(payload: TranscriptRequest) -> dict[str, object]:
    result = service.process(payload.transcript)
    return {"action_items": result.action_items}


@app.post("/email")
def generate_email(payload: TranscriptRequest) -> dict[str, object]:
    result = service.process(payload.transcript)
    return {"follow_up_email": result.follow_up_email}


@app.post("/meeting", response_model=MeetingNotesResponse)
def generate_meeting_notes(payload: TranscriptRequest) -> MeetingNotesResponse:
    transcript = payload.transcript.strip()
    if not transcript:
        raise HTTPException(status_code=400, detail="Transcript is required")

    notes = service.process(transcript)
    session = get_optional_session()
    if session is None:
        return notes.model_copy(update={"title": payload.title})

    try:
        meeting = save_meeting(session, transcript=transcript, notes=notes, title=payload.title)
        return meeting_to_response(meeting)
    finally:
        session.close()


@app.get("/meetings", response_model=list[MeetingListItem])
def get_meeting_history(limit: int = 20) -> list[MeetingListItem]:
    session = get_optional_session()
    if session is None:
        return []

    try:
        return [meeting_to_list_item(item) for item in list_meetings(session, limit=limit)]
    finally:
        session.close()


@app.get("/meetings/{meeting_id}", response_model=MeetingNotesResponse)
def get_meeting_detail(meeting_id: str) -> MeetingNotesResponse:
    session = get_optional_session()
    if session is None:
        raise HTTPException(status_code=503, detail="Database is not configured")

    try:
        meeting = get_meeting(session, meeting_id)
        if meeting is None:
            raise HTTPException(status_code=404, detail="Meeting not found")
        return meeting_to_response(meeting)
    finally:
        session.close()



def _register_upload_endpoint():
    # Only register the multipart upload endpoint when python-multipart is installed
    if importlib.util.find_spec("multipart") is None:
        return

    @app.post("/upload-audio")
    async def upload_audio(file: UploadFile = File(...)) -> dict:
        """Accept an audio upload. Transcription not implemented — this is a scaffold.

        Save the file to a temporary location and return a stub response.
        """
        target = Path("./.tmp")
        target.mkdir(parents=True, exist_ok=True)
        dest = target / file.filename
        with dest.open("wb") as f:
            shutil.copyfileobj(file.file, f)

        return {"status": "saved", "filename": str(dest), "note": "Transcription not implemented in this scaffold. Add Whisper or cloud STT to process."}


_register_upload_endpoint()


@app.post("/transcribe-audio", response_model=MeetingNotesResponse)
async def transcribe_audio(file: UploadFile = File(...), x_user_id: str | None = None) -> MeetingNotesResponse:
    """Receive audio, optionally transcribe via OpenAI Whisper, create a meeting, and return notes.

    Header `X-User-Id` can be provided to associate the meeting with a user.
    """
    # save temp file
    target = Path("./.tmp")
    target.mkdir(parents=True, exist_ok=True)
    dest = target / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    # try to transcribe with OpenAI if available
    transcript = None
    try:
        from openai import Audio, OpenAI  # type: ignore
        import openai

        if not openai.api_key:
            # try to read from settings
            from .settings import get_settings

            cfg = get_settings()
            if cfg.openai_api_key:
                openai.api_key = cfg.openai_api_key

        with dest.open("rb") as fh:
            resp = openai.Audio.transcribe("whisper-1", fh)
            transcript = resp.get("text") if isinstance(resp, dict) else None
    except Exception:
        transcript = None

    if not transcript:
        # fallback: return placeholder error to client
        raise HTTPException(status_code=400, detail="Transcription not available; set OPENAI_API_KEY or implement local STT.")

    # process and save meeting
    notes = service.process(transcript)
    session = get_optional_session()
    if session is None:
        return notes

    try:
        meeting = save_meeting(session, transcript=transcript, notes=notes, title=None, user_id=x_user_id)
        return meeting_to_response(meeting)
    finally:
        session.close()

