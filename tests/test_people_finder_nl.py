"""Who decides at a Dutch-language small business.

Same shapes as test_people_finder.py, in Dutch: an eigenaar on a card, a
directeur named in a sentence, team and about pages under their Dutch names.
Every business and person here is fictional.
"""

import pytest

from sellbird.collectors import people

DOMAIN = "administratievoorbeeld.test"
SITE = "Administratie Voorbeeld"


# ── names, including the Dutch tussenvoegsel ──

@pytest.mark.parametrize("text, expected", [
    ("Sanne Bakker", ("Sanne", "Bakker")),
    ("Pieter de Vries", ("Pieter", "de Vries")),
    ("Willem van den Berg", ("Willem", "van den Berg")),
    ("Marieke van der Laan", ("Marieke", "van der Laan")),
    ("Joost 't Hart", ("Joost", "'t Hart")),
    ("Anne-Fleur Smit", ("Anne-Fleur", "Smit")),
    ("Dhr. Pieter Jansen", ("Pieter", "Jansen")),
    ("Mevr. Sanne Bakker", ("Sanne", "Bakker")),
])
def test_dutch_names_keep_their_tussenvoegsel(text, expected):
    assert people.split_person_name(text) == expected


@pytest.mark.parametrize("text", [
    "Ons Team", "Over Ons", "Wie Zijn Wij", "Neem Contact Op",
    "Onze Diensten", "Gratis Kennismaking", "Veelgestelde Vragen",
])
def test_dutch_headings_are_not_a_person(text):
    assert not people.is_person_name(text)


# ── titles ──

@pytest.mark.parametrize("title", [
    "Eigenaar", "Eigenaresse", "Mede-eigenaar", "Medeeigenaar",
    "Oprichter", "Oprichtster", "Medeoprichter", "Mede-oprichter",
    "Directeur", "Directrice", "Algemeen directeur", "Algemeen Directrice",
    "Bestuurder", "Zaakvoerder", "Praktijkhouder", "Vennoot",
    "Directeur-grootaandeelhouder", "DGA",
    "Eigenaar en oprichter", "Oprichter & directeur",
])
def test_dutch_owner_titles(title):
    assert people.is_owner_title(title)


@pytest.mark.parametrize("title", [
    "Adjunct-directeur", "Onderdirecteur", "Plaatsvervangend directeur",
    "Directiesecretaresse", "Managementassistent", "Assistent-accountant",
    "Verkoopmedewerker", "Medewerker administratie", "Accountmanager",
    "Salesmanager", "Boekhouder", "Office manager",
])
def test_dutch_titles_that_are_not_the_owner(title):
    assert not people.is_owner_title(title)


@pytest.mark.parametrize("title", [
    "Oud-directeur", "Voormalig eigenaar", "Voormalige directrice",
    "Gepensioneerd oprichter", "Wijlen de oprichter",
])
def test_dutch_former_owners_are_not_owner_titles(title):
    assert not people.is_owner_title(title)


@pytest.mark.parametrize("title, targets, expected", [
    ("Eigenaar", ["Eigenaar"], True),
    ("Eigenaresse", ["Eigenaar"], True),
    ("Directrice", ["Directeur"], True),
    ("Eigenaar", ["Owner"], True),
    ("Owner", ["Eigenaar"], True),
    ("Oprichtster", ["Oprichter"], True),
    ("Adjunct-directeur", ["Directeur"], False),
    ("Verkoopmedewerker", ["Eigenaar", "Directeur"], False),
])
def test_title_matches_dutch_and_feminine(title, targets, expected):
    assert people.title_matches(title, targets) is expected


def test_a_dutch_only_icp_wants_the_owner():
    assert people.title_matches("", ["Eigenaar", "Oprichter"], owner=True)
    assert not people.title_matches("", ["Accountmanager"], owner=True)


def test_owner_rank_puts_the_eigenaar_first():
    assert people.owner_rank("Eigenaar") > people.owner_rank("Directeur") \
        > people.owner_rank("Accountmanager")
    assert people.owner_rank("Mede-eigenaar") > people.owner_rank("Bestuurder")


# ── a whole team page ──

TEAM_PAGE = """
<nav><a href="/">Home</a> <a href="/contact">Contact</a></nav>
<h2>Ons team</h2>
<div class="card"><h3>Sanne Bakker</h3><p>Eigenaresse</p></div>
<div><strong>Pieter de Vries</strong><br>Accountmanager</div>
<span>Willem van den Berg<br>Mede-eigenaar</span>
<div class="referenties">
  <p>"Prettige samenwerking, een aanrader."</p>
  <p>Marieke Visser, Directeur bij Quillnest</p>
</div>
"""


def test_dutch_team_page_finds_the_owners_first():
    found = people.find_people(
        [("https://administratievoorbeeld.test/ons-team", TEAM_PAGE)], DOMAIN, SITE)
    assert [(p["full_name"], p["title"], p["owner"]) for p in found] == [
        ("Sanne Bakker", "Eigenaresse", True),
        ("Willem van den Berg", "Mede-eigenaar", True),
        ("Pieter de Vries", "Accountmanager", False),
    ]


def test_a_quoted_customer_with_a_dutch_title_is_not_staff():
    assert people.title_names_other_org("Directeur bij Quillnest", DOMAIN, SITE)
    assert not people.title_names_other_org("Directeur bij Administratie Voorbeeld",
                                            DOMAIN, SITE)


def test_name_and_title_on_one_line_in_dutch():
    html = "<p>Willem van den Berg, Eigenaar</p>"
    found = people.people_from_lines(html, DOMAIN, SITE)
    assert [(p["full_name"], p["title"]) for p in found] == [
        ("Willem van den Berg", "Eigenaar")]


# ── which pages to read ──

def test_menu_links_follow_dutch_team_and_about_pages():
    nav = ('<a href="/over-ons">Over ons</a><a href="/ons-team">Ons team</a>'
           '<a href="/medewerkers">Medewerkers</a>'
           '<a href="/contact">Contact</a>'
           '<a href="/nieuws/tips">Nieuws</a>'
           '<a href="/diensten/belastingaangifte">Belastingaangifte</a>')
    links = people.menu_links(nav, "https://administratievoorbeeld.test/")
    assert links == ["https://administratievoorbeeld.test/ons-team",
                     "https://administratievoorbeeld.test/medewerkers",
                     "https://administratievoorbeeld.test/over-ons",
                     "https://administratievoorbeeld.test/contact"]


def test_menu_links_follow_wie_zijn_wij():
    nav = '<a href="/wie-zijn-wij">Wie zijn wij</a>'
    assert people.menu_links(nav, "https://administratievoorbeeld.test/") == [
        "https://administratievoorbeeld.test/wie-zijn-wij"]
