"""A CSV's industry column reaches the prospect, so the writer knows the kind of firm."""
import asyncio

from sellbird.importer import import_people, read_rows
from sellbird.state import StateManager


def test_industry_is_imported(tmp_path):
    people, problems = read_rows("email,company,industry\na@example.com,Firm,Architecture firm\nb@example.net,Other,\n")
    assert not problems

    async def go():
        state = StateManager(str(tmp_path / "t.db"))
        await state.init_db()
        await import_people(state, people)
        return [(await state.get_prospect_by_email(e)).industry for e in ("a@example.com", "b@example.net")]

    assert asyncio.run(go()) == ["Architecture firm", ""]
