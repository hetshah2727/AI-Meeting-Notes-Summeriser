from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.models import Base
from backend.app.repository import get_meeting, list_meetings, meeting_to_response, save_meeting
from backend.app.service import MeetingNotesService


def test_repository_persists_and_reads_meeting() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    service = MeetingNotesService()
    notes = service.process("The team decided to move deployment to AWS. John will finish frontend by Friday.")

    session = SessionLocal()
    try:
        saved = save_meeting(session, transcript="The team decided to move deployment to AWS.", notes=notes, title="Weekly Sync")
        assert saved.id

        loaded = get_meeting(session, saved.id)
        assert loaded is not None
        assert loaded.title == "Weekly Sync"
        assert len(list_meetings(session)) == 1

        response = meeting_to_response(loaded)
        assert str(response.id) == loaded.id
        assert response.follow_up_email.subject == "Meeting Follow-Up"
    finally:
        session.close()
