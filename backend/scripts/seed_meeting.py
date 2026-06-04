"""Seed a test meeting into the configured database using the app repository.

Run this with the project's virtualenv active:

    python backend/scripts/seed_meeting.py

It will create tables if needed and insert one meeting.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure repo root is on sys.path when running this script directly
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.database import engine, SessionLocal
from backend.app.models import Base
from backend.app.service import MeetingNotesService
from backend.app.repository import save_meeting


def main() -> None:
    if engine is None:
        raise RuntimeError("Database engine is not configured. Set DATABASE_URL in environment.")

    # ensure tables exist
    Base.metadata.create_all(bind=engine)

    transcript = (
        "Okay team, we decided to move deployment to AWS this quarter. "
        "John will finish frontend by Friday. Sarah should review the copy by Monday."
    )

    service = MeetingNotesService()
    notes = service.process(transcript)

    session = SessionLocal()
    try:
        meeting = save_meeting(session, transcript=transcript, notes=notes, title="Seeded Test Meeting")
        print("Created meeting:", meeting.id)
    finally:
        session.close()


if __name__ == "__main__":
    main()
