"""Who decides at a Japanese small business, read off its 会社概要 page.

The shapes a Japanese company profile names its representative in: title
and name on one line, title then name, the 代表者 label then the name, a
spaced title (代表取締役 会長), a name with no space (佐々木一郎), and a staff
card with the name first. Plus what is not this company's person: a group
company's representative, the company history, a former holder, and table
labels. Every business and person here is fictional.
"""

import asyncio

import pytest

from sellbird.collectors import people, people_ja
from sellbird.models.prospect import Prospect


def found(html, title="<title>株式会社サンプル不動産｜八王子の賃貸</title>"):
    page = f"<html><head>{title}</head><body>{html}</body></html>"
    return people.find_people([("https://sample.test/company/", page)], "sample.test")


def who(html, **kw):
    return [(p["last_name"], p["first_name"], p["title"]) for p in found(html, **kw)]


# ── names ──

@pytest.mark.parametrize("text, expected", [
    ("山田 太郎", ("太郎", "山田")),
    ("山田　太郎", ("太郎", "山田")),          # full-width space
    ("山田太郎", ("太郎", "山田")),
    ("佐々木一郎", ("一郎", "佐々木")),         # three-kanji family name
    ("東 一郎", ("一郎", "東")),
    ("東一郎", ("一郎", "東")),                # known one-kanji family name
    ("髙﨑 花子", ("花子", "髙﨑")),            # variant kanji kept as written
    ("山田 太郎氏", ("太郎", "山田")),
])
def test_japanese_names_split_family_first(text, expected):
    assert people_ja.split_japanese_name(text) == expected


@pytest.mark.parametrize("text", [
    "事業内容", "所在地", "資本金", "代表挨拶", "会社概要", "お問い合わせ", "スタッフ紹介",
    "代表取締役", "山田太郎就任", "TEL", "1,000万円", "",
])
def test_labels_and_headings_are_not_names(text):
    assert people_ja.split_japanese_name(text) is None


# ── titles ──

@pytest.mark.parametrize("title", [
    "代表取締役", "代表取締役社長", "代表取締役 会長", "代表者", "社長", "オーナー", "代表社員",
])
def test_representative_titles_are_owner_titles(title):
    assert people.is_owner_title(title)


@pytest.mark.parametrize("title", ["副社長", "社長室長", "社長補佐", "元社長", "前代表取締役", "取締役", "店長"])
def test_deputies_former_and_staff_are_not_owner_titles(title):
    assert not people.is_owner_title(title)


def test_japanese_icp_titles_match_like_owner_titles():
    icp = ["代表取締役", "社長", "Owner"]
    assert people.title_matches("代表取締役社長", icp)
    assert people.title_matches("代表者", icp)
    assert not people.title_matches("副社長", ["社長"])
    assert not people.title_matches("店長代理", ["店長"])
    assert people.title_matches("営業部 店長", ["店長"])


def test_english_titles_still_word_based():
    assert not people.title_matches("Vice President", ["President"])
    assert people.title_matches("Owner", ["代表取締役"])     # an owner satisfies a Japanese owner target


# ── a company profile ──

def test_title_and_name_on_one_line():
    assert who("<table><tr><th>代表者</th><td>代表取締役 山田 太郎</td></tr></table>") == [
        ("山田", "太郎", "代表取締役")]


def test_title_then_name_on_the_next_line():
    assert who("<dl><dt>代表取締役社長</dt><dd>鈴木 一郎</dd></dl>") == [("鈴木", "一郎", "代表取締役社長")]


def test_label_then_name():
    assert who("<dl><dt>代表者</dt><dd>高木 次郎</dd></dl>") == [("高木", "次郎", "代表者")]


def test_spaced_title_and_unspaced_long_name():
    got = who("<p>代表取締役 会長 佐々木一郎</p><p>代表取締役 社長 田村 花子</p>")
    assert ("田村", "花子", "代表取締役 社長") in got
    assert ("佐々木", "一郎", "代表取締役 会長") in got
    assert got[0][:2] == ("田村", "花子")          # the 社長 runs it day to day


def test_representative_outranks_staff():
    got = found("<p>中村 三郎</p><p>営業部 店長</p>"
                "<table><tr><td>代表者</td><td>代表取締役 山田 太郎</td></tr></table>")
    assert (got[0]["last_name"], got[0]["owner"]) == ("山田", True)
    assert ("中村", "営業部 店長") in [(p["last_name"], p["title"]) for p in got]


def test_group_company_representatives_are_skipped():
    html = ("<p>株式会社サンプル不動産（当社）</p><p>代表取締役 山田 太郎｜売買・賃貸</p>"
            "<p>株式会社サンプルパーキング</p><p>代表取締役 鈴木 一郎｜駐車場の運営</p>")
    assert who(html) == [("山田", "太郎", "代表取締役")]


def test_history_and_former_holders_are_skipped():
    html = ("<p>昭和48年</p><p>代表取締役社長に</p><p>山田太郎就任</p>"
            "<p>元社長 鈴木 一郎</p><p>故 田中 二郎</p>")
    assert who(html) == []


def test_a_note_about_a_person_is_not_a_group_company():
    html = ("<p>代表取締役 山田 太郎</p><p>(サンプル商事(株)代表取締役)</p>"
            "<p>取締役会長 鈴木 一郎</p>")
    assert ("鈴木", "一郎", "取締役会長") in who(html)


def test_english_pages_are_untouched():
    assert people_ja.people_from_japanese("<p>Dale Whitlock</p><p>Owner</p>") == []


# ── which pages to read ──

def test_japanese_menu_links_are_followed():
    home = ('<a href="/news/">お知らせ</a><a href="/gaiyou.html">会社概要</a>'
            '<a href="/message/">代表挨拶</a><a href="/rent/">賃貸物件</a>')
    links = people.menu_links(home, "https://sample.test/")
    assert links[:2] == ["https://sample.test/message/", "https://sample.test/gaiyou.html"]
    assert "https://sample.test/rent/" not in links


# ── the prospect ──

def test_japanese_name_reads_family_first():
    p = Prospect(first_name="太郎", last_name="山田", title="代表取締役", company="株式会社サンプル")
    assert p.full_name() == "山田 太郎"
    assert Prospect(first_name="Dale", last_name="Whitlock").full_name() == "Dale Whitlock"


def test_japanese_name_gets_the_published_inbox_never_a_pattern(monkeypatch):
    from sellbird.agents import scout as scout_mod

    s = scout_mod.Scout.__new__(scout_mod.Scout)
    s.env = None

    async def inbox(domain):
        return "info@sample.test"

    async def verify(email, env=None):
        return "guess"

    async def no_pattern(*a, **k):
        raise AssertionError("a Japanese name must not be pattern-guessed")

    s._find_inbox_address = inbox
    monkeypatch.setattr(scout_mod, "verify_published_address", verify)
    monkeypatch.setattr(scout_mod, "find_email", no_pattern)
    assert asyncio.run(s._resolve_email("太郎", "山田", "sample.test")) == ("info@sample.test", "guess")

    async def none(domain):
        return ""

    s._find_inbox_address = none
    assert asyncio.run(s._resolve_email("太郎", "山田", "sample.test")) == ("", "invalid")
