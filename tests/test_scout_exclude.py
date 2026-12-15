"""icp.exclude: Scout checks a company's homepage before looking for anyone there."""

from types import SimpleNamespace

import pytest

from sellbird.agents.scout import Scout
from sellbird.brain import BrainUnavailable


class FakeBrain:
    def __init__(self, answer, empty=False):
        self.answer, self.last_reply_empty, self.prompts = answer, empty, []

    async def think_json(self, prompt, **kw):
        self.prompts.append(prompt)
        return self.answer


def make_scout(answer, exclude=("Marketing agencies",), empty=False, pages=True):
    checked, searched = [], []

    async def mark(company_id):
        checked.append(company_id)

    async def read_site(domain):
        html = "<meta name='description' content='We run ads'><body>Acme studio</body>"
        return {"pages": [("https://acme.example", html)] if pages else []}

    async def team(domain):
        searched.append(domain)
        return []

    async def uncontacted(company_id):
        return False

    config = SimpleNamespace(icp=SimpleNamespace(titles=["Owner"], industries=[], exclude=list(exclude)))
    scout = Scout(brain=FakeBrain(answer, empty), state=SimpleNamespace(mark_prospects_checked=mark),
                  config=config, env=SimpleNamespace())
    scout._read_site, scout._scrape_team_page, scout._company_uncontacted = read_site, team, uncontacted
    scout.checked, scout.searched = checked, searched
    return scout


async def look(scout):
    return await scout._contacts_from_company("c1", "acme.example", "Acme", "Retail")


@pytest.mark.asyncio
@pytest.mark.parametrize("answer,excluded", [
    ({"exclude": True, "reason": "agency"}, True),
    ({"exclude": False, "reason": "a shop"}, False),
    ({"exclude": "maybe"}, True),
    (None, True),
    ([], True),
])
async def test_only_a_clear_no_lets_a_company_through(answer, excluded):
    scout = make_scout(answer)
    await look(scout)
    assert scout.searched == ([] if excluded else ["acme.example"])
    assert scout.checked == (["c1"] if excluded else [])
    assert "Marketing agencies" in scout.brain.prompts[0] and "We run ads" in scout.brain.prompts[0]


@pytest.mark.asyncio
async def test_no_answer_leaves_the_company_for_a_later_cycle():
    scout = make_scout(None, empty=True)
    with pytest.raises(BrainUnavailable):
        await look(scout)
    assert scout.checked == [] and scout.searched == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kw", [{"exclude": ()}, {"pages": False}])
async def test_no_rules_or_no_page_means_no_model_call(kw):
    scout = make_scout(None, **kw)
    await look(scout)
    assert scout.brain.prompts == [] and scout.searched == ["acme.example"]
