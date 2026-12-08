"""PEOPLE, in Japanese — who decides at a small Japanese business.

Cost: $0. Pure functions over HTML Scout already fetched, like people.py.

A Japanese company names its representative on its 会社概要 (company
profile) page, almost always in one of these shapes:

    代表取締役 山田 太郎            title and name on one line
    代表取締役社長 / 山田 太郎      title on one line, name on the next
    代表者 / 山田 太郎              the 代表者 label, then the name
    代表者 / 代表取締役 山田太郎    the label, then title and name
    山田 太郎 / 営業部 店長         a staff card: name first, then title

This module reads those, and is strict about what is not this company's
person: a group company's representative ("株式会社〇〇 / 代表取締役 …"),
someone in the company history ("…社長に山田太郎就任"), a former holder
("元社長", "故 …") and table labels that look like names ("事業内容").

A Japanese name can't be turned into an address pattern (kanji have no
single romanisation), so Scout gives these people the company's own
published inbox instead of a guessed address (see Scout._resolve_email).

Each person comes back in people.py's dict shape. ``last_name`` is the
family name (姓) and ``first_name`` the given name (名); ``full_name`` is the
name as the site wrote it.
"""

from __future__ import annotations

import re
import unicodedata

# ── characters ───────────────────────────────────────────────────────────

# Kanji (with 々 and ヶ, and the compatibility block, where 﨑 lives) and kana.
_KANJI = r"㐀-䶿一-鿿豈-﫿々ヶ"
_KANA = r"ぁ-ゖァ-ヺー"
_NAME_CH = f"[{_KANJI}{_KANA}]"
_JA_RE = re.compile(f"[{_KANJI}{_KANA}]")
_KANJI_RE = re.compile(f"[{_KANJI}]")


def has_japanese(text: str) -> bool:
    return bool(_JA_RE.search(text or ""))


def is_japanese_name(first: str, last: str) -> bool:
    """A name written in kanji or kana (no Latin letters to build an address from)."""
    name = f"{first or ''}{last or ''}"
    return bool(name) and has_japanese(name) and not re.search(r"[A-Za-z]", name)


def ja_norm(text: str) -> str:
    """NFKC (full-width letters and spaces, half-width kana, ㈱ -> (株)),
    except the CJK compatibility block, where NFKC would rewrite a name's
    own variant kanji."""
    return re.sub(r"[^豈-﫿]+",
                  lambda m: unicodedata.normalize("NFKC", m.group(0)), text or "").strip()


# ── titles ───────────────────────────────────────────────────────────────

# Longest first, so 代表取締役社長 is one title, not 代表 + 取締役 + 社長.
_TITLE_TOKENS = sorted("""
代表取締役社長 代表取締役会長 代表取締役副社長 代表取締役専務 代表取締役 代表執行役社長 代表執行役
代表社員 代表理事 代表者 代表 取締役社長 取締役会長 取締役副社長 専務取締役 常務取締役 取締役
執行役員 社長 会長 副社長 専務 常務 理事長 理事 社主 オーナー 創業者 院長 所長 支店長 副店長 店長
本部長 部長 次長 課長 係長 室長 主任 マネージャー 統括 兼
""".split(), key=len, reverse=True)
_TITLE_TOKEN_RE = "(?:" + "|".join(map(re.escape, _TITLE_TOKENS)) + ")"
# One or more title tokens, maybe spaced ("代表取締役 会長"), maybe joined by 兼.
_TITLE_SEQ = rf"{_TITLE_TOKEN_RE}(?:\s?{_TITLE_TOKEN_RE})*"
# Labels a company-profile table puts before the representative.
_LABEL = r"(?:代表者氏名|代表者名|代表者|役員\s?\(代表者\)|役員|代表)"
# A label before a title needs a separator: "代表者 代表取締役", "代表者:社長".
# Without one, "代表取締役" would read as the label 代表 and the title 取締役.
_LABEL_PREFIX = rf"(?:{_LABEL}(?:\s*[:：]\s*|\s+))"

# The person who runs the business. Matched in normalised text.
_OWNER_JA = re.compile(r"代表取締役|代表執行役|代表社員|代表理事|代表者|^代表$|社長|オーナー|創業者|社主|理事長")
# A rank below, or someone else's office: 副社長, 社長室長, 社長補佐, 店長代理.
_SUBORDINATE_JA = re.compile(r"副|補佐|代理|秘書|社長室|付$")
# Someone who used to hold it: 元社長, 前代表, 故, 初代, 先代, 名誉会長, 顧問.
_FORMER_JA = re.compile(r"^(?:元|前|故|初代|先代|名誉)|顧問|相談役")
# Words that make a "name" a heading, label or sentence instead.
_NOT_NAME = re.compile(
    r"所在|住所|資本|設立|創業|創立|事業|内容|従業|社員|免許|許可|認可|登録|加盟|取引|銀行|営業|時間|定休|"
    r"電話|本社|本店|支店|店舗|役員|沿革|挨拶|あいさつ|案内|概要|情報|会社|株式|有限|合同|不動産|管理|賃貸|"
    r"売買|仲介|問い?合|アクセス|地図|番号|決算|売上|国土|交通|大臣|知事|宅地|建物|責任|氏名|紹介|"
    r"スタッフ|メッセージ|代表|取締|社長|会長|専務|常務|就任|退任|逝去|様|御中|殿|一覧|詳細|理念|方針|"
    r"お客|物件|募集|採用|求人|地域|サービス|ホーム|トップ|ページ|ニュース|ブログ|お知らせ|プライバシー")
_FAMILY_3 = frozenset("""
佐々木 長谷川 五十嵐 久保田 小野寺 宇都宮 大久保 小笠原 長谷部 阿久津 曽我部 東海林 佐久間 小山田 波多野
野々村 小田切 大和田 日比野 宇佐美 伊集院 西園寺 勅使河 御手洗 長曽我 江戸川 小早川 小松崎 小野田 大河内
""".split())
_FAMILY_1 = frozenset("東 林 森 原 堀 関 辻 谷 星 泉 畑 柳 桜 島 嶋 沢 澤 杉 梅 菅 浜 濱 李 金 朴 崔 王 陳 張 劉 南 西 北".split())


def is_owner_title_ja(title: str) -> bool:
    t = ja_norm(title)
    if not t or _FORMER_JA.search(t):
        return False
    m = _OWNER_JA.search(t)
    if not m:
        return False
    # 副社長, 社長補佐, 社長室長: someone else's office, unless the title also
    # carries an unambiguous 代表 ("代表取締役 副社長" is still a representative).
    if _SUBORDINATE_JA.search(t) and not re.search(r"代表取締役|代表執行役|代表社員|代表理事|代表者", t):
        return False
    return True


def owner_rank_ja(title: str) -> int:
    t = ja_norm(title)
    if not t or _FORMER_JA.search(t):
        return 10
    if is_owner_title_ja(t):
        if "会長" in t and "社長" not in t:
            return 95       # 代表取締役会長: often the founder; the 社長 runs it day to day
        return 100
    if "会長" in t:
        return 70
    if re.search(r"取締役|専務|常務|執行役員", t) and not _SUBORDINATE_JA.search(t):
        return 60
    if re.search(r"本部長|部長|支店長|店長|所長|院長|マネージャー|統括", t) and not _SUBORDINATE_JA.search(t):
        return 40
    return 10


def title_matches_ja(title: str, target: str) -> bool:
    """Does a Japanese title satisfy a Japanese ICP target? Substring, since
    Japanese has no word boundaries, but never through 副/補佐/代理/元
    ("副社長" doesn't satisfy "社長", "店長代理" doesn't satisfy "店長")."""
    t, want = ja_norm(title).replace(" ", ""), ja_norm(target).replace(" ", "")
    if not t or not want or _FORMER_JA.search(t):
        return False
    start = t.find(want)
    while start != -1:
        before = t[start - 1] if start else ""
        after = t[start + len(want):]
        if before != "副" and not re.match(r"補佐|代理|室", after):
            return True
        start = t.find(want, start + 1)
    return False


# ── names ────────────────────────────────────────────────────────────────

_NAME_SPACED = re.compile(rf"^({_NAME_CH}{{1,4}}) ({_NAME_CH}{{1,5}})$")
_NAME_SOLID = re.compile(rf"^{_NAME_CH}{{2,6}}$")


def split_japanese_name(text: str) -> tuple[str, str] | None:
    """(given, family) for a name like "山田 太郎" or "佐々木一郎", else None.

    With a space the split is the site's own. Without one it is a guess:
    a two-kanji family name unless the name starts with a known one- or
    three-kanji family name (東, 佐々木). The full name is kept as written.
    """
    s = ja_norm(text)
    s = re.sub(r"\s*(?:氏|さん)$", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s or not _KANJI_RE.search(s) or _NOT_NAME.search(s):
        return None
    m = _NAME_SPACED.match(s)
    if m:
        return m.group(2), m.group(1)
    if not _NAME_SOLID.match(s):
        return None
    if s[:3] in _FAMILY_3 and len(s) >= 4:
        cut = 3
    elif len(s) == 3 and s[0] in _FAMILY_1:
        cut = 1
    else:
        cut = 2
    family, given = s[:cut], s[cut:]
    if not given:
        return None
    return given, family


# ── whose person is it ───────────────────────────────────────────────────

_CORP_FORM = re.compile(r"株式会社|有限会社|合同会社|合資会社|合名会社|一般社団法人|\((?:株|有)\)")


def _core(org: str) -> str:
    core = _CORP_FORM.sub("", ja_norm(org))
    return re.sub(r"[\s・|｜()（）「」\[\]【】]", "", core)


def _other_company(line: str, home_title: str) -> bool:
    """Does this line name a different company (a group company heading its
    own representative), rather than this business?"""
    line = ja_norm(line)
    if len(line) > 40 or re.search(r"当社|弊社", line):
        return False
    # A heading that IS a company name: the corporate form starts or ends it.
    # "役員(サンプル商事(株)代表取締役)" is a note about a person, not one.
    if not (re.match(_CORP_FORM.pattern, line) or re.search(f"(?:{_CORP_FORM.pattern})$", line)):
        return False
    core = _core(line)
    title = _core(home_title)
    if len(core) < 2:
        return False
    return core not in title and not (title and title in core)


def _clean_title(title: str) -> str:
    title = ja_norm(title)
    if not re.fullmatch(_LABEL, title):
        title = re.sub(rf"^{_LABEL_PREFIX}", "", title).strip()
    return title or "代表者"


# ── the pages ────────────────────────────────────────────────────────────

def _person(given, family, title, raw_name, line, url):
    from sellbird.collectors.people import _person as person
    p = person(given, family, title, source="card", evidence=line, url=url,
               full_name=re.sub(r"\s+", " ", ja_norm(raw_name)))
    p["owner"] = is_owner_title_ja(title)
    return p


def _is_title_line(line: str) -> bool:
    return bool(re.fullmatch(rf"{_LABEL_PREFIX}?{_TITLE_SEQ}|{_LABEL}", line))


def people_from_japanese(html: str, domain: str = "", site_name: str = "", url: str = "",
                         home_title: str = "") -> list[dict]:
    """Representatives and staff a Japanese page names. Empty for a page
    with no Japanese on it, so other sites cost nothing."""
    from sellbird.collectors.people import drop_quoted, page_lines

    if not has_japanese(html):
        return []
    lines = [ja_norm(l) for l in page_lines(drop_quoted(html))]
    lines = [l for l in lines if l]
    home_title = home_title or site_name
    found, seen, claimed = [], set(), set()

    def add(name: tuple[str, str], raw: str, title: str, evidence: str, idx: int):
        given, family = name
        key = (family, given)
        claimed.add(idx)
        if key in seen:
            return
        seen.add(key)
        found.append(_person(given, family, _clean_title(title), raw, evidence, url))

    inline = re.compile(
        rf"^{_LABEL_PREFIX}?(?P<title>{_TITLE_SEQ})\s*(?P<name>{_NAME_CH}{{1,4}} {_NAME_CH}{{1,5}}|{_NAME_CH}{{2,6}})"
        rf"(?:\s*(?:氏|さん))?(?:\s*[|｜/／(（:：].*)?$")
    for i, line in enumerate(lines):
        if len(line) > 80 or re.search(r"就任|退任|逝去|故\s|に$", line):
            continue
        prev = lines[i - 1] if i else ""
        # 1. "代表取締役 山田 太郎" (maybe after a 代表者 label, maybe with a note after ｜)
        m = inline.match(line)
        if m:
            name = split_japanese_name(m.group("name"))
            title = m.group("title")
            if name and not _FORMER_JA.search(title) and not _other_company(prev, home_title):
                add(name, m.group("name"), title, line, i)
                continue
        # 2. "代表取締役社長" or "代表者" alone, then the name on the next line
        if _is_title_line(line) and i + 1 < len(lines):
            nxt = lines[i + 1]
            name = split_japanese_name(nxt)
            if name and not re.search(r"就任|退任", nxt) and not _FORMER_JA.search(line) \
                    and not _other_company(prev, home_title):
                add(name, nxt, line, f"{line} {nxt}", i + 1)
    # 3. A staff card: the name, then a line ending in a title ("営業部 店長").
    for i, line in enumerate(lines[:-1]):
        if i in claimed or (i and _is_title_line(lines[i - 1])):
            continue
        name = split_japanese_name(line)
        nxt = lines[i + 1]
        if not name or len(nxt) > 40 or not re.search(rf"{_TITLE_TOKEN_RE}$", nxt):
            continue
        if _FORMER_JA.search(nxt) or (i + 1) in claimed:
            continue
        title = re.split(r"[/／・\s]", nxt)[-1] if len(nxt) > 20 else nxt
        add(name, line, title, f"{line} {nxt}", i)
    return found


def home_title_of(html: str) -> str:
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", html or "")
    return ja_norm(re.sub(r"\s+", " ", m.group(1))) if m else ""


# ── which pages to read ──────────────────────────────────────────────────

# Menu labels and path segments for the pages where a Japanese business
# names its people, weighted like people._LINK_WEIGHTS.
LINK_WEIGHTS_JA = (
    (3, r"代表挨拶|代表者挨拶|社長挨拶|ご挨拶|ごあいさつ|挨拶|トップメッセージ|役員紹介|役員|スタッフ紹介|"
        r"社員紹介|スタッフ|greeting|message|aisatsu|top-?message"),
    (2, r"会社概要|会社案内|会社情報|企業情報|企業概要|会社紹介|私たちについて|当社について|"
        r"gaiyou?|outline|profile|corporate|corp|kaisha|annai"),
    (1, r"お問い?合わ?せ|toiawase|inquiry"),
)
