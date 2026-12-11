"""LATAM phone numbers to E.164, with a mobile / landline / invalid type.

The type comes from `phonenumbers` (per-country metadata), not hard-coded
prefixes, so it keeps up when a numbering plan changes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

import phonenumbers
from phonenumbers import PhoneNumberFormat
from phonenumbers import PhoneNumberType as PNT


class PhoneType(StrEnum):
    MOBILE = "MOBILE"
    LANDLINE = "LANDLINE"
    INVALID = "INVALID"


_MOBILE_TYPES = {PNT.MOBILE}
_LANDLINE_TYPES = {PNT.FIXED_LINE}
# FIXED_LINE_OR_MOBILE: ambiguo en algunos países; no se asume móvil.

# Colombia, marcación antigua "03X + número de 7 dígitos" (X = indicativo de
# área de 1 dígito: 1 Bogotá, 2 Cali/Pacífico, 4 Medellín, 5 Costa, 6 Eje
# Cafetero, 7 Oriente, 8 Sur). Hoy equivale a 60X + 7 dígitos.
_CO_LEGACY = re.compile(r"^03([1-8])(\d{7})$")
# Colombia, marcación de 8 dígitos "X + 7 dígitos" (con o sin el 57 delante),
# como aún publican muchos negocios de Bogotá: 1 7454111 → 601 7454111.
_CO_EIGHT = re.compile(r"^(?:57)?([1-8])(\d{7})$")
# Indicativo de área (3 dígitos tras el 57) por ciudad, para los números de 7
# dígitos sin indicativo. Solo se usa cuando la ciudad se conoce.
_CO_CITY_AREA = {
    "bogota": "601", "soacha": "601", "chia": "601", "cota": "601",
    "cali": "602", "palmira": "602", "popayan": "602",
    "medellin": "604", "envigado": "604", "itagui": "604", "sabaneta": "604",
    "bello": "604", "rionegro": "604",
    "barranquilla": "605", "cartagena": "605", "santa marta": "605",
    "soledad": "605", "monteria": "604",
    "bucaramanga": "607", "floridablanca": "607", "cucuta": "607",
    "pereira": "606", "manizales": "606", "armenia": "606",
}


def _fold(text: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def co_area_for(city: str) -> str:
    """Indicativo de 3 dígitos (601...) de una ciudad colombiana, o ''."""
    low = _fold(city)
    for name, area in _CO_CITY_AREA.items():
        if re.search(rf"\b{re.escape(name)}\b", low):
            return area
    return ""


@dataclass(frozen=True)
class NormalizedPhone:
    raw: str
    e164: str | None
    phone_type: PhoneType

    @property
    def is_mobile(self) -> bool:
        return self.phone_type is PhoneType.MOBILE


def _invalid(raw: str) -> NormalizedPhone:
    return NormalizedPhone(raw=raw, e164=None, phone_type=PhoneType.INVALID)


def _digits_candidates(raw: str, region: str, calling_code: int,
                       city: str = "") -> list[str]:
    """Formas candidatas del número, de la más a la menos específica."""
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return []
    cands: list[str] = []
    cc = str(calling_code)
    if raw.strip().startswith("+"):
        cands.append("+" + digits)
    if digits.startswith("00"):  # Prefijo internacional (0057...).
        cands.append("+" + digits[2:])
    if region == "CO":
        m = _CO_LEGACY.match(digits)
        if m:
            cands.append(f"+{cc}60{m.group(1)}{m.group(2)}")
        m = _CO_EIGHT.match(digits)
        if m and not digits.startswith(f"{cc}60"):
            cands.append(f"+{cc}60{m.group(1)}{m.group(2)}")
        if len(digits) == 7 and digits[0] != "0":
            area = co_area_for(city)
            if area:
                cands.append(f"+{cc}{area}{digits}")
    if digits.startswith(cc) and len(digits) > len(cc) + 6:  # 576042223344
        cands.append("+" + digits)
    cands.append(f"+{cc}{digits.lstrip('0')}" if region != "CO" else f"+{cc}{digits}")
    return cands


def normalize_phone(raw: str | None, region: str = "CO",
                    city: str = "") -> NormalizedPhone:
    """Normaliza `raw` a E.164 y lo clasifica. Nunca lanza excepciones.

    `city` (opcional) permite completar números locales de 7 dígitos; si la
    ciudad no se conoce no se adivina ningún indicativo."""
    raw = raw or ""
    code = phonenumbers.country_code_for_region(region)
    if code == 0 or not raw.strip():
        return _invalid(raw)
    for cand in _digits_candidates(raw, region, code, city):
        try:
            num = phonenumbers.parse(cand, None)
        except phonenumbers.NumberParseException:
            continue
        if num.country_code != code or not phonenumbers.is_valid_number(num):
            continue
        ntype = phonenumbers.number_type(num)
        e164 = phonenumbers.format_number(num, PhoneNumberFormat.E164)
        if ntype in _MOBILE_TYPES:
            return NormalizedPhone(raw, e164, PhoneType.MOBILE)
        if ntype in _LANDLINE_TYPES:
            return NormalizedPhone(raw, e164, PhoneType.LANDLINE)
        # Gratuitos, premium, VoIP, etc.: no sirven como contacto comercial.
        return _invalid(raw)
    return _invalid(raw)


def pick_whatsapp_candidate(phones: list[NormalizedPhone]) -> str | None:
    """Primer móvil válido, respetando el orden (Maps antes que web)."""
    for p in phones:
        if p.is_mobile and p.e164:
            return p.e164
    return None
