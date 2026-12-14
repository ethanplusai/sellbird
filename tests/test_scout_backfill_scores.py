"""Backfilled prospects are scored before they're saved.

They used to be saved with score 0, so the scorer's rules (a competitor
scores low and drops out) never ran on them and the Writer wrote for them.
"""

from types import SimpleNamespace

import pytest

from sellbird.agents.scout import Scout
from sellbird.config import ComplianceConfig
from sellbird.models.prospect import Prospect


class FakeState:
    def __init__(self):
        self.saved = []

    async def companies_needing_prospects(self, limit=10, **kw):
        return [{"id": "c1", "domain": "lantern.example", "name": "Lantern", "industry": "Retail"},
                {"id": "c2", "domain": "rival.example", "name": "Rival Agency", "industry": "Retail"}]

    async def mark_prospects_checked(self, company_id):
        pass

    async def add_prospect(self, prospect):
        self.saved.append(prospect)
        return "p1"


class FakeBrain:
    async def think_json(self, prompt, **kw):
        # Second person works at an agency: the scorer marks them low.
        return [{"index": 1, "score": 80}, {"index": 2, "score": 10}]


@pytest.mark.asyncio
async def test_backfill_scores_and_drops_low_fits():
    config = SimpleNamespace(
        icp=SimpleNamespace(titles=["Owner"], industries=["Retail"], geography=[], company_size="1-50"),
        product=SimpleNamespace(description="Websites for shops"),
        channels=SimpleNamespace(linkedin=SimpleNamespace(enabled=False)),
        compliance=ComplianceConfig(),
    )
    state = FakeState()
    scout = Scout(brain=FakeBrain(), state=state, config=config,
                  env=SimpleNamespace(hunter_api_key=""))

    async def contacts(company_id, domain, company_name, industry, source):
        return [Prospect(first_name="Sam", last_name="Lee", email=f"sam@{domain}",
                         company=company_name, company_id=company_id, title="Owner",
                         industry=industry, source=source)]

    scout._contacts_from_company = contacts
    assert await scout._prospect_via_known_companies() == 1
    assert [p.company for p in state.saved] == ["Lantern"]
    assert state.saved[0].score == 80
