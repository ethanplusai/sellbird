"""Turkish replies: opt-outs, what only looks like one, escalation, quotes."""

import pytest

from sellbird.agents.handler import OurText, _escalates, _flat, _opt_out_reason
from sellbird.config import TURKISH_OPT_OUT_WORDS, ComplianceConfig
from sellbird.integrations.mail_provider import strip_quoted_reply
from tests.test_compliance_footer import _reply, _reply_after_sending
from tests.test_outbox_native import state  # noqa: F401  (state is a fixture)

TURKISH_LINE = ("Bu konuda bilgi almak istemiyorsanız bu maili 'istemiyorum' diye yanıtlamanız "
                "yeterli. Sizi bir daha rahatsız etmeyiz.")


@pytest.mark.parametrize("reply", [
    # Typed with Turkish letters, without them, and in capitals.
    "İstemiyorum", "istemiyorum", "İSTEMİYORUM", "ISTEMIYORUM", "İstemiyoruz.",
    "İstemiyorum, teşekkürler", "Teşekkürler, istemiyoruz.", "istemiyorum lütfen",
    "Hayır teşekkürler", "Hayır, teşekkür ederim.", "hayir tesekkurler", "Hayır.",
    "İptal", "RET", "Red", "Dur",
    "Beni listenizden çıkarın.", "beni listenizden cikarin", "BENİ LİSTENİZDEN ÇIKARIN",
    "Lütfen beni mail listenizden çıkarın.", "Listenizden beni çıkarır mısınız?",
    "Mail adresimi listenizden çıkarabilir misiniz?", "Bizi listeden çıkartın lütfen.",
    "E-posta adresimi listenizden silin.", "Listenizden çıkarılmak istiyorum.",
    "Listeden çıkmak istiyorum.", "Beni çıkarın.", "Bilgilerimi silin.",
    "Kaydımı silmenizi rica ederim.", "Adresimi sisteminizden kaldırın.",
    "Abonelikten çıkmak istiyorum.", "Aboneliğimi iptal edin.",
    "Artık mail almak istemiyorum.", "Bu tür e-postalar almak istemiyoruz.",
    "Tanıtım maili almak istemiyorum, teşekkürler.",
    "Bana mail atmayın.", "Lütfen bir daha mail göndermeyin.", "Bir daha yazmayın.",
    "Bize tekrar e-posta göndermeyiniz.", "Rahatsız etmeyin.", "Lütfen bizi rahatsız etmeyin.",
    "Mail göndermeyi bırakın.", "Mailleri durdurun.", "Mail gönderimini kesin.",
    "İletişim izni vermiyorum.", "Onayımı geri alıyorum.",
    "İlgilenmiyoruz.", "ilgilenmiyoruz", "Şu an ilgilenmiyoruz, teşekkürler.",
    "Bu konuyla ilgilenmiyoruz.", "Teşekkürler ama ilgilenmiyoruz.",
    "Şu an ihtiyacımız yok.", "Teşekkürler, şu an ihtiyacımız yok.",
    "Gerek yok, teşekkürler.", "Merhaba,\n\nİlgilenmiyoruz.\n\nİyi çalışmalar\nAyşe Örnek",
    "İstemiyorum\n\niPhone'umdan gönderildi", "İlgilenmiyoruz\nAndroid için Outlook'u edinin",
])
def test_turkish_opt_outs(reply):
    assert _opt_out_reason(reply, reply) is not None, reply


@pytest.mark.parametrize("reply", [
    # Interested, or a question.
    "İlgileniyoruz, fiyat gönderir misiniz?", "Merhaba, toplantı ayarlayalım.",
    "Sorun yok, teşekkürler. Salı uygun.", "Hiç sorun yok, teşekkürler!",
    "Evet ya da hayır, teşekkürler", "Neden hayır, teşekkürler, konuşalım.",
    "Bu fırsatı kaçırmak istemiyorum, ne zaman görüşebiliriz?",
    "Teklif kesin mi?", "Teklifi mail atın lütfen.",
    # About a product or a list, not about us writing to them.
    "Ürünü listeden çıkardık.", "Listeden çıkarmayın, ilgileniyoruz.",
    "Eski ürünü listemizden kaldırdık, yenisini konuşalım.",
    "Hosting'e ihtiyacımız yok, sadece web sitesi lazım.",
    "Toplantıya gerek yok, teşekkürler, mailden devam edelim.",
    "İlgilenmiyoruz ama ortağım ilgilenebilir.",
    # Narrowed to a time, or asked to be reached another way.
    "Ocak'a kadar mail atmayın, sonra konuşalım.", "Bayramdan önce yazmayın lütfen.",
    "Mail atmayın, WhatsApp'tan yazın.", "Bana mail göndermeyin, telefonla arayın.",
])
def test_turkish_that_is_not_an_opt_out(reply):
    assert _opt_out_reason(reply, reply) is None, reply


def test_every_turkish_reply_an_opt_out_line_can_ask_for_is_caught():
    for word in TURKISH_OPT_OUT_WORDS:
        assert _opt_out_reason(word, word), word


def test_turkish_opt_out_lines_are_accepted():
    for line in (TURKISH_LINE,
                 "İlgilenmiyorsanız 'hayır teşekkürler' yazmanız yeterli.",
                 "Bu e-postaları almak istemiyorsanız yanıtlamanız yeterli, sizi listemizden "
                 "çıkaralım.",
                 "Bir daha yazmamamı isterseniz söylemeniz yeterli.",
                 "ILGILENMIYORSANIZ YANITLAMANIZ YETERLI, BIR DAHA MAIL ATMAYACAGIM."):
        assert ComplianceConfig(opt_out_line=line).opt_out_line == line


def test_turkish_lines_that_dont_say_it_stops_or_ask_for_a_click_are_refused():
    import pydantic
    for bad in ("İyi çalışmalar dileriz!", "Teşekkürler, saygılarımızla.",
                "Listeden çıkmak için buraya tıklayın.",
                "Abonelikten çıkmak için tıklayınız."):
        with pytest.raises(pydantic.ValidationError):
            ComplianceConfig(opt_out_line=bad)


def test_our_own_turkish_footer_quoted_back_is_not_an_opt_out():
    ours = OurText([TURKISH_LINE])
    their = ours.remove(f"İlgileniyoruz, fiyat nedir?\n> {TURKISH_LINE}")
    assert _opt_out_reason(their, "İlgileniyoruz, fiyat nedir?") is None


@pytest.mark.parametrize("reply", [
    "Avukatımıza ilettik.", "Hakkınızda yasal işlem başlatacağız.", "KVKK kapsamında verilerimi silin.",
    "Kişisel verilerimi nereden aldınız?", "BTK'ya şikayet edeceğim.", "İYS'ye bildireceğim.",
    "Sizi spam olarak bildirdim.", "Dava açacağım.",
])
def test_turkish_threats_and_data_requests_need_a_human(reply):
    assert _escalates(_flat(reply))


@pytest.mark.parametrize("reply", [
    "Fiyatlarınız nedir?", "Ekibimiz 5 kişi, dava takip modülü olur mu?",
])
def test_ordinary_turkish_replies_dont_escalate(reply):
    assert not _escalates(_flat(reply))


GMAIL_TR_QUOTE = (
    "İlgileniyoruz, fiyat alabilir miyiz?\n\n"
    "Örnek Satış <satis@example.com>, 21 Ara 2026 Pzt, 15:34 tarihinde şunu\nyazdı:\n"
    "> Merhaba,\n> Kısa bir not.\n")
OUTLOOK_TR_QUOTE = (
    "İlgileniyoruz, fiyat alabilir miyiz?\n\n"
    "Kimden: Örnek Satış <satis@example.com>\nGönderildi: 21 Aralık 2026 Pazartesi 15:34\n"
    "Kime: jane@acme.example\nKonu: Merhaba\n\nMerhaba,\nKısa bir not.\n")


def test_turkish_quote_headers_are_cut():
    assert strip_quoted_reply(GMAIL_TR_QUOTE) == "İlgileniyoruz, fiyat alabilir miyiz?"
    assert strip_quoted_reply(OUTLOOK_TR_QUOTE) == "İlgileniyoruz, fiyat alabilir miyiz?"
    assert strip_quoted_reply(
        "Teşekkürler.\n\n-----Özgün İleti-----\nKimden: x") == "Teşekkürler."


def test_a_long_turkish_reply_is_quick():
    import time
    text = "beni listenizden mail atmayin ilgilenmiyoruz " * 20000
    started = time.monotonic()
    _opt_out_reason(text, text)
    assert time.monotonic() - started < 2


@pytest.mark.asyncio
async def test_a_turkish_opt_out_reaches_the_handler(state):
    status, _ = await _reply(state, "Beni listenizden çıkarın lütfen.")
    assert status == "opted_out"


@pytest.mark.asyncio
async def test_a_turkish_opt_out_under_a_turkish_quote_is_honoured(state):
    body = ("İstemiyorum\n\nÖrnek Satış <satis@example.com>, 21 Ara 2026 Pzt, 15:34 tarihinde "
            "şunu yazdı:\n> Merhaba,\n> " + TURKISH_LINE)
    status, _ = await _reply_after_sending(
        state, body, sent_bodies=["Merhaba,\n" + TURKISH_LINE], line=TURKISH_LINE)
    assert status == "opted_out"


@pytest.mark.asyncio
async def test_an_interested_turkish_reply_quoting_our_footer_stays_a_lead(state):
    body = ("İlgileniyoruz, salı görüşelim.\n\nÖrnek Satış <satis@example.com>, 21 Ara 2026 Pzt, "
            "15:34 tarihinde şunu yazdı:\n> Merhaba,\n> " + TURKISH_LINE)
    status, prompts = await _reply_after_sending(
        state, body, sent_bodies=["Merhaba,\n" + TURKISH_LINE], line=TURKISH_LINE)
    assert status != "opted_out" and prompts
