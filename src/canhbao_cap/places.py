"""Province names, their official codes, and the lists bulletins write them in."""

from __future__ import annotations

import re
import unicodedata

# Codes of the 34 provinces and cities, Decision 19/2025/QD-TTg, in force since 1 July 2025.
PROVINCE_CODES = {
    "Hà Nội": "01", "Cao Bằng": "04", "Tuyên Quang": "08", "Điện Biên": "11", "Lai Châu": "12",
    "Sơn La": "14", "Lào Cai": "15", "Thái Nguyên": "19", "Lạng Sơn": "20", "Quảng Ninh": "22",
    "Bắc Ninh": "24", "Phú Thọ": "25", "Hải Phòng": "31", "Hưng Yên": "33", "Ninh Bình": "37",
    "Thanh Hóa": "38", "Nghệ An": "40", "Hà Tĩnh": "42", "Quảng Trị": "44", "Huế": "46",
    "Đà Nẵng": "48", "Quảng Ngãi": "51", "Gia Lai": "52", "Khánh Hòa": "56", "Đắk Lắk": "66",
    "Lâm Đồng": "68", "Đồng Nai": "75", "Hồ Chí Minh": "79", "Tây Ninh": "80", "Đồng Tháp": "82",
    "Vĩnh Long": "86", "An Giang": "91", "Cần Thơ": "92", "Cà Mau": "96",
}

# North to south along the coast, because bulletins write "từ Hà Tĩnh đến Đắk Lắk".
COAST = (
    "Quảng Ninh", "Hải Phòng", "Hưng Yên", "Ninh Bình", "Thanh Hóa", "Nghệ An", "Hà Tĩnh",
    "Quảng Trị", "Huế", "Đà Nẵng", "Quảng Ngãi", "Gia Lai", "Đắk Lắk", "Khánh Hòa", "Lâm Đồng",
)

_TONE = dict(zip(
    "oà oá oả oã oạ oè oé oẻ oẽ oẹ uỳ uý uỷ uỹ uỵ".split(),
    "òa óa ỏa õa ọa òe óe ỏe õe ọe ùy úy ủy ũy ụy".split(),
))
_TONE_RE = re.compile(r"(?<!q)(" + "|".join(_TONE) + r")(?![^\W\d_])", re.IGNORECASE)


def _tone(match: re.Match[str]) -> str:
    old = match.group(1)
    new = _TONE[old.lower()]
    return "".join(n.upper() if o.isupper() else n for o, n in zip(old, new))


def normalise(text: str) -> str:
    """One spelling for text that bulletins write two ways: "Hoá" and "Hóa", "luỹ" and "lũy"."""
    text = unicodedata.normalize("NFC", text).replace("\u00a0", " ").replace("\t", " ")
    text = re.sub("[\u2013\u2014]", "-", text)
    text = _TONE_RE.sub(_tone, text)
    return text.replace("Đăk Lăk", "Đắk Lắk").replace("ĐĂK LĂK", "ĐẮK LẮK")


_BY_KEY = {name.lower(): name for name in PROVINCE_CODES}
_LEAD = re.compile(r"^(?:(?:trên|tại|ở|khu vực|các|tỉnh|thành phố|tp\.?|từ)(?=[\s/.]|$)|[\s/.])+", re.IGNORECASE)


def _one(text: str) -> str | None:
    name = _LEAD.sub("", text).strip(" .:").lower()
    # "TP.Huế" has no space after the dot, so the prefix may still be attached.
    return _BY_KEY.get(name)


def read_provinces(text: str) -> tuple[list[str], list[str]]:
    """Reads "Quảng Trị, Quảng Ngãi đến Đắk Lắk" and fills in the range.

    Returns the provinces and every piece that is not one. A name that is not understood is
    handed back, never dropped: a missing province is the worst mistake a warning can make.
    """
    text = re.sub(r"(?i)\btp\.\s*", "TP ", normalise(text))
    found: list[str] = []
    unknown: list[str] = []
    for part in re.split(r",|\s+và\s+", text, flags=re.IGNORECASE):
        if not _LEAD.sub("", part).strip(" .:"):
            continue
        ends = re.split(r"\s+(?:đến|tới)\s+", part, flags=re.IGNORECASE)
        names = [_one(e) for e in ends]
        if len(names) == 1 and names[0]:
            found.append(names[0])
        elif (len(names) == 2 and names[0] in COAST and names[1] in COAST
              and COAST.index(names[0]) < COAST.index(names[1])):
            found.extend(COAST[COAST.index(names[0]):COAST.index(names[1]) + 1])
        else:
            unknown.append(part.strip())
    return list(dict.fromkeys(found)), unknown
