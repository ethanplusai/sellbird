"""Scout's own web search uses the same junk filter as `sellbird discover`.

Before, only `discover` filtered junk. Scout's company search let news sites,
data vendors, job boards and government bodies in, and the fit score then
ranked them like brands (a search-phrase sector, a "founder", a verified
inbox). Scout now drops them before any request or row.
"""

from types import SimpleNamespace

import pytest

from sellbird.agents.scout import Scout
from sellbird.collectors.discover import is_junk

REAL = "lantern.example"


class FakeState:
    async def company_exists(self, domain):
        return False


def make_scout():
    config = SimpleNamespace(
        icp=SimpleNamespace(titles=["Owner"], industries=["Skincare brand"], geography=["Nederland"],
                            keyword_variants={}, company_size="1-50 employees"),
        channels=SimpleNamespace(linkedin=SimpleNamespace(enabled=False)),
    )
    scout = Scout(brain=None, state=FakeState(), config=config, env=SimpleNamespace(hunter_api_key=""))
    scout._seen_domains = set()
    scout._seen_prospect_keys = set()
    return scout


@pytest.mark.parametrize("domain", [
    "acmedirectory.example",        # a directory
    "jobs.example",                 # a job site named for the job
    "skinjobs.example",                  # ...and one with the word in its name
    "nl.beautyvacatures.example",
    "politie.nl",                   # a Dutch government body
    "www.rijksoverheid.nl",
])
def test_candidate_domain_rejects_junk(domain):
    assert is_junk(domain)
    assert make_scout()._is_candidate_domain(domain) is False


def test_candidate_domain_keeps_a_real_company():
    assert make_scout()._is_candidate_domain(REAL) is True


@pytest.mark.asyncio
async def test_search_drops_category_pages_by_their_title(monkeypatch):
    scout = make_scout()
    scout._queries_this_cycle = 0
    scout._build_company_search_queries = lambda: ["skincare brand"]

    async def search(query):
        return [("https://listpage.example/", ""), (f"https://{REAL}/", "")]

    async def scrape(domain):
        return {"name": "List of skincare brands" if domain == "listpage.example" else "Lantern"}

    scout._web_search = search
    scout._scrape_company_info = scrape
    found = await scout._find_companies_via_search()
    assert [c["domain"] for c in found] == [REAL]
