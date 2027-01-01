"""Who decides at a Brazilian small business.

Same shapes as test_people_finder_fr.py, in Portuguese. Every business and
person here is fictional.
"""

import pytest

from sellbird.agents.scout import Scout
from sellbird.collectors import people
from sellbird.collectors.profile import ProfileCollector, title_looks_like_role

DOMAIN = "informaticaexemplo.test"
SITE = "Informática Exemplo"
URL = "https://informaticaexemplo.test/sobre"


def prose(html):
    return [(p["full_name"], p["title"]) for p in people.people_from_prose(html, DOMAIN, SITE)]


def found(html):
    return [(p["full_name"], p["title"], p["owner"]) for p in people.find_people([(URL, html)], DOMAIN, SITE)]


@pytest.mark.parametrize("text, expected", [
    ("João da Silva", ("João", "da Silva")),
    ("Ana do Nascimento", ("Ana", "do Nascimento")),
    ("Dra. Paula Souza", ("Paula", "Souza")),
    ("Sr. José Lima", ("José", "Lima")),
    ("Márcia Falcão", ("Márcia", "Falcão")),
    ("Maria da Conceição", ("Maria", "da Conceição")),
])
def test_brazilian_names_are_names(text, expected):
    assert people.split_person_name(text) == expected


@pytest.mark.parametrize("text", [
    "Nossa Equipe", "Fale Conosco", "Quem Somos", "Assistência Técnica", "Suporte Técnico",
    "São Paulo", "Saiba Mais", "Trabalhe Conosco", "Sócio Fundador"])
def test_portuguese_headings_are_not_a_person(text):
    assert not people.is_person_name(text)


@pytest.mark.parametrize("title", [
    "Sócio", "Sócia", "Sócio-proprietário", "Sócia proprietária", "Sócio-administrador",
    "Sócia-fundadora", "Sócio Diretor", "Proprietário", "Proprietária", "Dono", "Dona",
    "Fundador", "Fundadora", "Cofundadora", "Presidente", "Diretor Geral", "Diretora Executiva",
    "Diretor-Presidente", "CEO e Fundador", "Socio-proprietario"])
def test_portuguese_owner_titles(title):
    assert people.is_owner_title(title) and title_looks_like_role(title)
    assert not people.title_names_other_org(title, DOMAIN, SITE)
    assert Scout._infer_seniority(None, title) == "c_suite"


@pytest.mark.parametrize("title", [
    "Vice-presidente", "Diretor Comercial", "Diretor Geral Adjunto", "Assistente do Diretor Geral",
    "Secretária da Presidente", "Ex-sócio", "Antigo proprietário", "Sócio aposentado",
    "Gerente", "Técnico em informática", "Associate", "Sales Associate"])
def test_portuguese_titles_that_are_not_the_owner(title):
    assert not people.is_owner_title(title)


@pytest.mark.parametrize("title, targets, expected", [
    ("Sócia-proprietária", ["Sócio-proprietário"], True),
    ("Dona", ["Proprietário"], True),
    ("Sócio", ["Owner"], True),
    ("Owner", ["Dono"], True),
    ("Propriétaire", ["Sócia-administradora"], True),
    ("Diretora Comercial", ["Diretor Comercial"], True),
    ("Gerente Comercial", ["Gerente Comercial"], True),
    ("Diretora Comercial", ["Dono", "Sócio"], False),
    ("Diretor Comercial Adjunto", ["Diretor Comercial"], False),
    ("Assistente do Diretor Comercial", ["Diretor Comercial"], False),
    ("Assistente Comercial", ["Assistente Comercial"], True),
    ("Vice-presidente", ["Presidente"], False),
    ("Ex-sócio", ["Sócio"], False),
])
def test_title_matches_portuguese_and_feminine(title, targets, expected):
    assert people.title_matches(title, targets) is expected


def test_owner_rank_orders_portuguese_titles():
    ranks = [people.owner_rank(t) for t in (
        "Sócia-proprietária", "Sócio", "Diretor Geral", "Gerente Geral", "Gerente Comercial", "Atendente")]
    assert ranks == sorted(ranks, reverse=True) and len(set(ranks)) == len(ranks)


@pytest.mark.parametrize("title, expected", [
    ("Diretora Comercial", "director"), ("Diretor Geral Adjunto", "director"),
    ("Gerente Comercial", "manager"), ("Coordenador de TI", "manager"), ("Supervisora", "manager"),
    ("Vice-presidente", "vp"), ("Técnico em informática", "individual"),
    # "cto" inside "director", "coo" inside "coordinator"
    ("Director of Sales", "director"), ("Project Coordinator", "individual"),
    ("CTO", "c_suite"), ("COO", "c_suite"), ("CEO & Founder", "c_suite"),
])
def test_infer_seniority(title, expected):
    assert Scout._infer_seniority(None, title) == expected


@pytest.mark.parametrize("html, expected", [
    ("Fundada em 1998 por João da Silva, a empresa atende a região.", ("João da Silva", "Founder")),
    ("Fundada em março de 1998 pelo empresário João da Silva.", ("João da Silva", "Founder")),
    ("A empresa foi criada por Ana Lima.", ("Ana Lima", "Founder")),
    ("Nosso fundador, João da Silva, tem 30 anos de experiência.", ("João da Silva", "Fundador")),
    ("A equipe é liderada pela sócia Ana Lima.", ("Ana Lima", "Sócia")),
    ("Ana Lima, sócia-proprietária da Informática Exemplo, cuida do suporte.",
     ("Ana Lima", "Sócia-proprietária")),
    ("Ana Lima é proprietária da empresa desde 2010.", ("Ana Lima", "Proprietária")),
    ("Ana Lima é a fundadora e diretora.", ("Ana Lima", "Fundadora e diretora")),
    ("João da Silva fundou a empresa em 1998.", ("João da Silva", "Founder")),
    ("Ana Clara Souza Lima fundou a empresa em 2014.", ("Ana Clara Souza Lima", "Founder")),
    ("Fundada em 2014 por Ana Clara de Souza Lima.", ("Ana Clara de Souza Lima", "Founder")),
    ("João da Silva fundou a Informática Exemplo.", ("João da Silva", "Founder")),
])
def test_portuguese_owner_sentences(html, expected):
    assert prose(f"<p>{html}</p>") == [expected]


@pytest.mark.parametrize("html", [
    "Ana Lima, proprietária da Quillnest, recomenda nossos serviços.",
    "João da Silva fundou a Quillnest em 2005.",
    "Site criado por João da Silva.",
    "Evento com João da Silva e sócio convidado.",
    "Lei assinada pelo presidente João da Silva.",
])
def test_portuguese_sentences_about_someone_else(html):
    assert prose(f"<p>{html}</p>") == []


@pytest.mark.parametrize("title, other", [
    ("Sócia da Quillnest", True), ("Proprietário do Restaurante Quillnest", True),
    ("Dono, Quillnest", True), ("Diretora na Quillnest", True),
    ("CEO · Quillnest", True), ("Sócia fundadora · Contadora", False), ("Sócio · CRC/SC 000000", False),
    ("Sócio da Informática Exemplo", False), ("Diretor de Vendas", False),
    ("Diretor de Operações e Marketing", False), ("Sócio-fundador, Diretor Comercial", False),
    ("Presidente Executivo", False), ("Gerente da Loja", False), ("Diretora da Área Técnica", False),
])
def test_a_title_at_another_company(title, other):
    assert people.title_names_other_org(title, DOMAIN, SITE) is other


TEAM_PAGE = """
<h2>Nossa equipe</h2>
<div><h3>Carla Souza</h3><p>Diretora de Vendas</p></div>
<div><strong>João da Silva</strong><br>Sócio-administrador</div>
<span>Ana do Nascimento<br>Sócia-proprietária</span>
<div><h3>Assistência Técnica</h3><p>Técnicos e analistas de plantão</p></div>
<p>Bruno Costa - Técnico em informática</p>
<div class="depoimentos"><p>Ótimo serviço!</p><p>Paulo Reis, Proprietário</p></div>
"""


def test_portuguese_team_page_finds_the_owners_first():
    assert found(TEAM_PAGE) == [
        ("Ana do Nascimento", "Sócia-proprietária", True),
        ("João da Silva", "Sócio-administrador", True),
        ("Carla Souza", "Diretora de Vendas", False),
    ]


def test_detect_people_flags_portuguese_decision_makers():
    people_ = ProfileCollector(state=None).detect_people(TEAM_PAGE, domain=DOMAIN, site_name=SITE)
    assert {p["full_name"] for p in people_ if p["is_decision_maker"]} == {
        "Carla Souza", "João da Silva", "Ana do Nascimento"}


def test_a_founder_who_died_or_was_followed_is_dropped():
    current = "<div><h3>Ana Lima</h3><p>Proprietária</p></div>"
    assert found("<p>Fundada em 1970 por José Lima.</p>" + current) == [("Ana Lima", "Proprietária", True)]
    assert found("<p>Fundada em 1970 por José Lima.</p><p>José Lima faleceu em 2009.</p>") == []


def test_one_person_named_two_ways_is_listed_once():
    html = "<p>Ana Clara Souza Lima fundou a empresa.</p><p>Fundada em 2014 por Ana Clara Souza Lima.</p>"
    assert found(html) == [("Ana Clara Souza Lima", "Founder", True)]


def test_the_middle_of_a_sentence_is_not_a_title():
    assert found("<p>Conheça o <strong>Método Quillnest</strong> e seu fundador</p>") == []


def test_first_person_bio_in_portuguese():
    html = ("<html><head><title>Ana Lima | Informática Exemplo</title></head><body>"
            "<p>Fundei a empresa em 1998.</p></body></html>")
    assert prose(html) == [("Ana Lima", "Founder")]
