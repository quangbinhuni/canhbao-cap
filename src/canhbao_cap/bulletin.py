"""Reads one flash-flood and landslide bulletin of Vietnam's national forecasting center.

The reader never guesses. If the hazard, area, level or time is missing or contradictory,
``parse`` raises ``BulletinError`` and names every problem it found.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

from .places import PROVINCE_CODES, normalise, read_provinces

VIETNAM = timezone(timedelta(hours=7))  # no daylight saving
HAZARDS = {"lũ quét": "flash flood", "sạt lở đất": "landslide", "sụt lún đất": "land subsidence"}

MESSAGES = {
    "unsupported": "not a flash-flood and landslide bulletin (TIN CẢNH BÁO LŨ QUÉT, SẠT LỞ ĐẤT)",
    "no-number": "no bulletin number such as 'Số: LQSL_645/07h30/DBQG'",
    "no-date": "no valid date 'ngày .. tháng .. năm ..'",
    "no-time": "no closing line 'Tin phát lúc: ..h..'",
    "time-mismatch": "the time in the number differs from the closing line",
    "no-window": "no period 'Trong .. giờ tới, nguy cơ'",
    "no-area": "no province in the title",
    "area-unknown": "a place in the title is not one of the 34 provinces",
    "no-level": "a province has no risk level",
    "level-unclear": "a risk level could not be read",
    "level-conflict": "two different risk levels for the same place",
    "level-outside-area": "a risk level for a province that the title does not name",
}


@dataclass(frozen=True)
class Problem:
    code: str
    text: str = ""

    def __str__(self) -> str:
        return MESSAGES[self.code] + (f": {self.text!r}" if self.text else "")


class BulletinError(ValueError):
    """The bulletin was refused. ``problems`` lists every reason."""

    def __init__(self, problems: list[Problem]):
        self.problems = problems
        super().__init__("; ".join(str(p) for p in problems))


@dataclass(frozen=True)
class Rain:
    """Forecast rain in mm. ``local`` is the higher amount expected in some places."""

    provinces: list[str]
    low: int
    high: int
    local: int | None = None
    local_is_minimum: bool = False


@dataclass(frozen=True)
class Bulletin:
    number: str
    issued: datetime
    expires: datetime
    hazards: list[str]
    levels: dict[str, int]
    """Official risk level, 1 to 5, for every province in the title."""
    communes: dict[str, list[str]]
    rain: list[Rain]
    text: str = field(repr=False)
    warnings: list[str] = field(default_factory=list)
    is_sample: bool = False

    @property
    def provinces(self) -> list[str]:
        return list(self.levels)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["issued"] = self.issued.isoformat()
        data["expires"] = self.expires.isoformat()
        data["province_codes"] = {p: PROVINCE_CODES[p] for p in self.levels}
        return data


def _read_levels(flat: str, area: list[str], problems: list[Problem]) -> dict[str, int]:
    section = re.search(r"cấp độ rủi ro thiên tai[^:]*:(.*?)(?=\s5\.\s|Tin phát lúc|$)", flat, re.I)
    general: int | None = None
    own: dict[str, int] = {}
    body = re.sub(r"\bTP\.", "TP", section.group(1), flags=re.I) if section else ""
    for part in re.split(r"[;.]", body):
        if not part.strip():
            continue
        m = re.fullmatch(r"(.*?)cấp\s*(\d)\s*", part, re.I)
        provinces, unknown = read_provinces(m.group(1)) if m else ([], [])
        if not m or unknown or not 1 <= int(m.group(2)) <= 5:
            problems.append(Problem("level-unclear", part.strip()))
            continue
        level = int(m.group(2))
        if not provinces:
            if general not in (None, level):
                problems.append(Problem("level-conflict", part.strip()))
            general = level
        for p in provinces:
            if p not in area:
                problems.append(Problem("level-outside-area", p))
            elif own.get(p, level) != level:
                problems.append(Problem("level-conflict", p))
            own[p] = level
    levels = {}
    for p in area:
        level = own.get(p, general)
        if level is None:
            if not any(x.code == "level-unclear" for x in problems):
                problems.append(Problem("no-level", p))
        else:
            levels[p] = level
    return levels


_AMOUNT = re.compile(r"(\d+)\s*-\s*(\d+)\s*mm(?:\s*,?\s*có (?:nơi|mưa)\s*(trên\s*)?(\d+)\s*mm)?", re.I)


def _read_rain(flat: str, area: list[str], warnings: list[str]) -> list[Rain]:
    section = re.search(r"lượng mưa tích lũy phổ biến(.*?)(?=\s3\.\s|$)", flat, re.I)
    out = []
    for part in (section.group(1) if section else "").split(";"):
        m = _AMOUNT.search(part)
        if not m:
            continue
        place = re.sub(r"^\s*(?:như sau\s*:)?", "", part[:m.start()], flags=re.I)
        provinces, unknown = read_provinces(re.sub(r"(?:\s+(?:có\s+)?mưa)?(?:^|\s+)(?:từ)?\s*$", "", place, flags=re.I))
        for name in unknown:
            warnings.append(f"rain forecast: place not understood: {name!r}")
        for name in provinces:
            if name not in area:
                warnings.append(f"rain forecast names {name}, but the title does not")
        out.append(Rain(provinces or ([] if unknown else list(area)), int(m[1]), int(m[2]),
                        int(m[4]) if m[4] else None, bool(m[3])))
    return out


def _names(text: str) -> list[str]:
    return [n for n in (s.strip(" .") for s in re.split(r"[,;]", text)) if n]


def _read_province_lines(lines: list[str], area: list[str], warnings: list[str]) -> dict[str, list[str]]:
    """Reads "Quảng Trị: Tà Rụt; Ba Lòng, Đakrông", one province a line. Lines may wrap."""
    out: dict[str, list[str]] = {}
    current = None
    for line in lines:
        head, colon, rest = line.partition(":")
        provinces, unknown = read_provinces(head.lstrip("-• ")) if colon else ([], [head])
        if len(provinces) == 1 and not unknown:
            current = provinces[0]
            if current not in area:
                warnings.append(f"commune list names {current}, but the title does not")
            out[current] = _names(rest)
        elif current and line:
            out[current] += _names(line)
    return out


def _read_communes(flat: str, lines: list[str], area: list[str], warnings: list[str]) -> dict[str, list[str]]:
    def first(pattern: str, start: int = 0) -> int | None:
        return next((i for i in range(start, len(lines)) if re.match(pattern, lines[i], re.I)), None)

    out: dict[str, list[str]] = {}
    especially = re.search(r"đặc biệt tại các xã/phường:?\s*(.*?)(?=\.\s*(?:\d\.\s|Chi tiết|Tin phát|$)|\s4\.\s)", flat, re.I)
    if especially and len(area) == 1:
        out[area[0]] = _names(especially.group(1))
    elif especially:
        begin = first(r"3\.\s") or 0
        end = first(r"4\.\s", begin)
        bullets = first(r"[-•]", begin)
        if bullets is not None and (end is None or bullets < end):
            out = _read_province_lines(lines[bullets:end], area, warnings)
    appendix = first(r"phụ lục")
    if appendix is not None:
        out.update(_read_province_lines(lines[appendix + 1:], area, warnings))
    if not out and (especially or re.search(r"phụ lục 1", flat, re.I)):
        warnings.append("this bulletin has a commune list that was not read")
    return out


def parse(text: str) -> Bulletin:
    """Reads the text of one bulletin, or raises ``BulletinError``."""
    problems: list[Problem] = []
    warnings: list[str] = []
    lines = [re.sub(r" +", " ", l).strip() for l in normalise(text).splitlines()]
    flat = " ".join(l for l in lines if l)

    title_match = re.search(r"TIN CẢNH BÁO.*?(?=\s\d\.\s|$)", flat)
    title = title_match.group(0) if title_match else ""
    if not re.match(r"TIN CẢNH BÁO\s+(?:LŨ QUÉT|SẠT LỞ)", title):
        raise BulletinError([Problem("unsupported")])
    hazards = [h for h in HAZARDS if h in title.lower()]

    _, _, place = title.partition("KHU VỰC")
    area, unknown = read_provinces(place)
    problems += [Problem("area-unknown", u) for u in unknown]
    if not area and not unknown:
        problems.append(Problem("no-area"))

    number = re.search(r"Số:\s*([^\s/]+/(\d{1,2})h(\d{2})/[^\s]+)", flat)
    date = re.search(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", flat, re.I)
    closing = re.search(r"Tin phát lúc:?\s*(\d{1,2})h(\d{2})", flat, re.I)
    window = re.search(r"Trong\s+(?:\d{1,2}\s*-\s*)?(\d{1,2})\s+giờ tới,?\s*nguy cơ", flat, re.I)
    if not number:
        problems.append(Problem("no-number"))
    if not closing:
        problems.append(Problem("no-time"))
    if not window:
        problems.append(Problem("no-window"))
    issued = None
    if not date:
        problems.append(Problem("no-date"))
    elif closing:
        try:
            issued = datetime(int(date[3]), int(date[2]), int(date[1]), int(closing[1]), int(closing[2]), tzinfo=VIETNAM)
        except ValueError:
            problems.append(Problem("no-date", f"{date[0]} {closing[0]}"))
        if number and (int(number[2]), int(number[3])) != (int(closing[1]), int(closing[2])):
            problems.append(Problem("time-mismatch", f"{number[1]} / {closing[0]}"))

    levels = _read_levels(flat, area, problems)
    if problems:
        raise BulletinError(problems)
    assert number and window and issued  # each has a problem above when missing
    return Bulletin(
        number=number[1], issued=issued, expires=issued + timedelta(hours=int(window[1])),
        hazards=hazards, levels=levels, communes=_read_communes(flat, lines, area, warnings),
        rain=_read_rain(flat, area, warnings), text=text.strip(), warnings=warnings,
        is_sample="BẢN TIN GIẢ ĐỊNH" in flat,
    )
