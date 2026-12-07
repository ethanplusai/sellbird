"""writer.personal_follow_ups: emails 2 and 3 written per person, not per batch."""
import pytest
import pytest_asyncio

from sellbird.state import StateManager


@pytest_asyncio.fixture
async def state(tmp_path):
    s = StateManager(str(tmp_path / "f.db"))
    await s.init_db()
    return s


@pytest.mark.asyncio
async def test_follow_ups_are_written_for_each_person_when_on(state):
    from tests.test_writer_feedback import RecordingBrain, prospect, writer
    pid = await prospect(state, "Ana")
    w = writer(RecordingBrain({"subject": "hi", "body": "Hi Ana, who answers the phones?"}), state, "gmail")
    w.config.writer = __import__("types").SimpleNamespace(personal_follow_ups=True)
    await w._personalize_first_emails("c1", [await state.get_prospect(pid)])
    rows = sorted(await state.get_outbox(), key=lambda r: r["step"])
    assert [r["step"] for r in rows] == [1, 2, 3]
    assert all(r["status"] == "pending_review" for r in rows)
    assert rows[0]["send_at"] < rows[1]["send_at"] < rows[2]["send_at"]


@pytest.mark.asyncio
async def test_only_the_first_email_by_default(state):
    from tests.test_writer_feedback import RecordingBrain, prospect, writer
    pid = await prospect(state, "Ana")
    w = writer(RecordingBrain({"subject": "hi", "body": "Hi Ana, who answers the phones?"}), state, "gmail")
    await w._personalize_first_emails("c1", [await state.get_prospect(pid)])
    assert [r["step"] for r in await state.get_outbox()] == [1]
