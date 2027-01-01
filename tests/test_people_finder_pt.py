"""Portuguese (Brazil) menus: which pages the people finder reads."""

import pytest

from sellbird.collectors import people

SITE = "https://informaticaexemplo.test/"


def test_menu_links_follow_portuguese_team_about_and_contact_pages():
    nav = ('<a href="/contato">Contato</a><a href="/sobre-nos">Sobre nós</a>'
           '<a href="/nossa-equipe">Nossa equipe</a><a href="/servicos/redes">Redes</a>'
           '<a href="/noticias/sobre">Notícias</a>')
    assert people.menu_links(nav, SITE) == [
        SITE + "nossa-equipe", SITE + "sobre-nos", SITE + "contato"]


@pytest.mark.parametrize("path", [
    "quem-somos", "quem-somos.html", "nosso-time", "diretoria", "socios", "fundadores", "sobre",
    "sobre-a-empresa", "empresa", "a-empresa", "nossa-empresa", "conheca-a-empresa", "nossa-historia",
    "hist%C3%B3ria", "contato", "fale-conosco"])
def test_the_path_alone_is_enough(path):
    assert people.menu_links(f'<a href="/{path}"><img src="x.png"></a>', SITE) == [SITE + path]


@pytest.mark.parametrize("label", [
    "Quem Somos", "Nosso time", "Sócios", "Sobre", "Empresa", "A Empresa", "Nossa História", "Fale conosco"])
def test_the_label_alone_is_enough(label):
    assert people.menu_links(f'<a href="/p1">{label}</a>', SITE) == [SITE + "p1"]


@pytest.mark.parametrize("path, label", [
    ("book-a-time", "Book a time"), ("sobremesas", "Sobremesas"),
    ("abrir-empresa", "Abrir empresa"), ("abertura-de-empresa", "Abertura de empresa"),
    ("sistema-para-empresas", "Sistema para empresas"), ("servicos", "Serviços")])
def test_lookalikes_are_not_people_pages(path, label):
    assert people.menu_links(f'<a href="/{path}">{label}</a>', SITE) == []
