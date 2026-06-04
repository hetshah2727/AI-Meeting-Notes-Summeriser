from backend.app.service import clean_transcript, extract_action_items, MeetingNotesService


def test_clean_transcript_removes_fillers() -> None:
    text = "Um, actually we should ship the dashboard by Friday."
    cleaned = clean_transcript(text)

    assert "Um" not in cleaned
    assert "actually" not in cleaned.lower()
    assert "Friday" in cleaned


def test_extract_action_items_from_sentence() -> None:
    items = extract_action_items("John will finish frontend by Friday. Sarah should review the copy by Monday.")

    assert len(items) == 2
    assert items[0].person == "John"
    assert items[0].deadline == "Friday"


def test_meeting_service_returns_structured_output() -> None:
    service = MeetingNotesService()
    result = service.process("The team decided to move deployment to AWS. John will finish frontend by Friday.")

    assert result.summary
    assert result.decisions
    assert result.action_items
    assert result.follow_up_email.subject == "Meeting Follow-Up"

