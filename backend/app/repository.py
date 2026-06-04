from __future__ import annotations

from sqlalchemy import select, inspect, text
from sqlalchemy.orm import Session

from .models import ActionItemRecord, Base, Meeting
from .schemas import MeetingListItem, MeetingNotesResponse


def create_tables(engine) -> None:
    Base.metadata.create_all(bind=engine)


def _derive_title(title: str | None, summary: str, transcript: str) -> str | None:
    if title and title.strip():
        return title.strip()
    for source in (summary, transcript):
        cleaned = source.strip()
        if cleaned:
            first_sentence = cleaned.split(".", 1)[0].strip()
            return first_sentence[:120] or None
    return None


def save_meeting(session: Session, transcript: str, notes: MeetingNotesResponse, title: str | None = None, user_id: str | None = None) -> Meeting:
    insp = inspect(session.get_bind())
    meeting_cols = [c["name"] for c in insp.get_columns("meetings")]

    derived_title = _derive_title(title, notes.summary, transcript)

    # If DB already has our newer columns, use ORM path
    if "source_type" in meeting_cols:
        meeting = Meeting(
            title=derived_title,
            source_type=notes.source_type,
            transcript=transcript,
            cleaned_transcript=notes.cleaned_transcript,
            summary=notes.summary,
            key_points=notes.key_points,
            decisions=notes.decisions,
            deadlines=notes.deadlines,
            follow_up_subject=notes.follow_up_email.subject,
            follow_up_body=notes.follow_up_email.body,
        )
        # attach optional user_id if model has the attribute
        try:
            if user_id is not None:
                setattr(meeting, "user_id", user_id)
        except Exception:
            pass

        meeting.action_items = [
            ActionItemRecord(
                person=item.person,
                task=item.task,
                deadline=item.deadline,
                status=item.status,
            )
            for item in notes.action_items
        ]

        session.add(meeting)
        session.commit()
        session.refresh(meeting)
        return meeting

    # Legacy/alternate schema: insert only columns that exist
    import uuid

    insert_cols = []
    params = {}
    if "id" in meeting_cols:
        insert_cols.append("id")
        params["id"] = str(uuid.uuid4())
    if user_id and "user_id" in meeting_cols:
        insert_cols.append("user_id")
        params["user_id"] = user_id
    for col in ("title", "transcript", "cleaned_transcript", "summary"):
        if col in meeting_cols:
            insert_cols.append(col)
            params[col] = derived_title if col == "title" else (transcript if col == "transcript" else getattr(notes, col))

    col_sql = ",".join(insert_cols)
    val_sql = ",".join(f":{c}" for c in insert_cols)
    stmt = text(f"INSERT INTO meetings ({col_sql}) VALUES ({val_sql}) RETURNING id, created_at")
    res = session.execute(stmt, params)
    row = res.fetchone()
    session.commit()
    meeting_id = row[0] if row is not None else None

    # insert action items mapping to existing action_items schema
    ai_cols = [c["name"] for c in insp.get_columns("action_items")]
    import uuid as _uuid

    for item in notes.action_items:
        ai_data = {
            "meeting_id": meeting_id,
            "assignee": item.person,
            "task_description": item.task,
            "deadline": item.deadline,
            "status": item.status,
        }
        # Many legacy schemas expect `deadline` as a date; only include if ISO date
        import re
        if ai_data.get("deadline") and not re.match(r"^\d{4}-\d{2}-\d{2}$", ai_data.get("deadline")):
            ai_data["deadline"] = None
        cols = [k for k in ai_data.keys() if k in ai_cols and ai_data[k] is not None]
        if "id" in ai_cols:
            cols.insert(0, "id")
            ai_data["id"] = str(_uuid.uuid4())
        if not cols:
            continue
        col_sql = ",".join(cols)
        val_sql = ",".join(f":{c}" for c in cols)
        ins = text(f"INSERT INTO action_items ({col_sql}) VALUES ({val_sql})")
        params = {k: ai_data[k] for k in cols}
        session.execute(ins, params)
    session.commit()

    # Fetch the inserted meeting row to return a simple object
    fetched = session.execute(text("SELECT * FROM meetings WHERE id = :id"), {"id": meeting_id}).mappings().first()

    class _Simple:
        pass

    m = _Simple()
    if fetched is not None:
        for k, v in fetched.items():
            setattr(m, k, v)
    else:
        setattr(m, "id", meeting_id)

    # Attach action_items list
    ais = session.execute(text("SELECT * FROM action_items WHERE meeting_id = :id"), {"id": meeting_id}).mappings().all()
    m.action_items = []
    for r in ais:
        m.action_items.append(type("X", (), {})())
        obj = m.action_items[-1]
        setattr(obj, "person", r.get("assignee"))
        setattr(obj, "task", r.get("task_description"))
        setattr(obj, "deadline", r.get("deadline"))
        setattr(obj, "status", r.get("status"))

    return m


def list_meetings(session: Session, limit: int = 20) -> list[Meeting]:
    insp = inspect(session.get_bind())
    meeting_cols = [c["name"] for c in insp.get_columns("meetings")]

    if "source_type" in meeting_cols:
        statement = select(Meeting).order_by(Meeting.created_at.desc()).limit(limit)
        return list(session.scalars(statement).unique())

    # Legacy schema: select only common list fields
    rows = session.execute(
        text("SELECT id, title, summary, created_at FROM meetings ORDER BY created_at DESC LIMIT :limit"),
        {"limit": limit},
    ).mappings().all()

    class _Simple:
        pass

    results: list[_Simple] = []
    for r in rows:
        m = _Simple()
        setattr(m, "id", r.get("id"))
        setattr(m, "title", r.get("title"))
        setattr(m, "summary", r.get("summary"))
        setattr(m, "created_at", r.get("created_at"))
        results.append(m)
    return results


def get_meeting(session: Session, meeting_id: str) -> Meeting | None:
    insp = inspect(session.get_bind())
    meeting_cols = [c["name"] for c in insp.get_columns("meetings")]

    if "source_type" in meeting_cols:
        return session.get(Meeting, meeting_id)

    row = session.execute(text("SELECT * FROM meetings WHERE id = :id"), {"id": meeting_id}).mappings().first()
    if row is None:
        return None

    class _Simple:
        pass

    m = _Simple()
    for k, v in row.items():
        setattr(m, k, v)

    ais = session.execute(text("SELECT * FROM action_items WHERE meeting_id = :id"), {"id": meeting_id}).mappings().all()
    m.action_items = []
    for r in ais:
        obj = type("X", (), {})()
        setattr(obj, "person", r.get("assignee"))
        setattr(obj, "task", r.get("task_description"))
        setattr(obj, "deadline", r.get("deadline"))
        setattr(obj, "status", r.get("status"))
        m.action_items.append(obj)

    return m


def meeting_to_response(meeting: Meeting) -> MeetingNotesResponse:
    def _safe(attr, default=None):
        return getattr(meeting, attr, default)

    return MeetingNotesResponse(
        id=_safe("id"),
        title=_safe("title"),
        created_at=_safe("created_at"),
        source_type=_safe("source_type", "transcript"),
        cleaned_transcript=_safe("cleaned_transcript", ""),
        summary=_safe("summary", ""),
        key_points=list(_safe("key_points", []) or []),
        decisions=list(_safe("decisions", []) or []),
        action_items=[
            {
                "person": getattr(item, "person", None),
                "task": getattr(item, "task", getattr(item, "task_description", "")),
                "deadline": getattr(item, "deadline", None),
                "status": getattr(item, "status", "open"),
            }
            for item in _safe("action_items", [])
        ],
        deadlines=list(_safe("deadlines", []) or []),
        follow_up_email={"subject": _safe("follow_up_subject", ""), "body": _safe("follow_up_body", "")},
    )


def meeting_to_list_item(meeting: Meeting) -> MeetingListItem:
    return MeetingListItem(
        id=getattr(meeting, "id"),
        title=getattr(meeting, "title", None),
        summary=getattr(meeting, "summary", ""),
        created_at=getattr(meeting, "created_at", None),
    )
