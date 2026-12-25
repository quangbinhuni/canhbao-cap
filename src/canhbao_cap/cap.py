"""Writes a bulletin as a Common Alerting Protocol 1.2 message."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Mapping

from .bulletin import HAZARDS, Bulletin
from .places import PROVINCE_CODES

NAMESPACE = "urn:oasis:names:tc:emergency:cap:1.2"
STATUSES = ("Actual", "Exercise", "System", "Test", "Draft")
SEVERITIES = ("Extreme", "Severe", "Moderate", "Minor", "Unknown")


def to_cap(
    bulletin: Bulletin,
    *,
    sender: str,
    status: str = "Draft",
    severity: Mapping[int, str] | None = None,
    web: str | None = None,
    english: bool = True,
) -> str:
    """Returns CAP 1.2 XML with one ``info`` block for each risk level and language.

    ``sender`` identifies whoever publishes the CAP message (you), not the forecasting center.
    ``status`` stays "Draft" until a person decides otherwise.
    ``severity`` maps the Vietnamese level (1 to 5) to a CAP severity. No official mapping is
    known to this project, so without one the severity is "Unknown" and the level itself is
    always given in the ``vn:risk-level`` parameter.
    """
    if not sender or re.search(r"[\s,<&]", sender):
        raise ValueError("sender must not be empty or contain spaces, commas, < or &")
    if status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    if bulletin.is_sample and status == "Actual":
        raise ValueError("a made-up sample bulletin cannot have status Actual")
    severity = dict(severity or {})
    if bad := [v for v in severity.values() if v not in SEVERITIES]:
        raise ValueError(f"not a CAP severity: {bad[0]!r}")

    ET.register_namespace("", NAMESPACE)
    alert = ET.Element(f"{{{NAMESPACE}}}alert")

    def add(parent: ET.Element, name: str, value: str | None = None) -> ET.Element:
        node = ET.SubElement(parent, f"{{{NAMESPACE}}}{name}")
        node.text = value
        return node

    def pair(parent: ET.Element, name: str, key: str, value: str) -> None:
        node = add(parent, name)
        add(node, "valueName", key)
        add(node, "value", value)

    issued = bulletin.issued.isoformat(timespec="seconds")
    add(alert, "identifier", f"{sender}-{bulletin.issued:%Y%m%d}-{bulletin.number.replace('/', '-')}")
    add(alert, "sender", sender)
    add(alert, "sent", issued)
    add(alert, "status", status)
    add(alert, "msgType", "Alert")
    add(alert, "source", bulletin.number)
    add(alert, "scope", "Public")

    for level in sorted(set(bulletin.levels.values()), reverse=True):
        provinces = [p for p, l in bulletin.levels.items() if l == level]
        for language in ("vi-VN", "en-US") if english else ("vi-VN",):
            vietnamese = language == "vi-VN"
            hazards = ", ".join(bulletin.hazards if vietnamese else (HAZARDS[h] for h in bulletin.hazards))
            event = hazards[0].upper() + hazards[1:]
            info = add(alert, "info")
            add(info, "language", language)
            add(info, "category", "Geo")
            add(info, "category", "Met")
            add(info, "event", event)
            add(info, "urgency", "Expected")
            add(info, "severity", severity.get(level, "Unknown"))
            add(info, "certainty", "Unknown")  # "nguy cơ" (risk) gives no probability
            add(info, "effective", issued)
            add(info, "expires", bulletin.expires.isoformat(timespec="seconds"))
            places = ", ".join(provinces)
            if vietnamese:
                add(info, "headline", f"{event}: rủi ro thiên tai cấp {level} tại {places}")
                add(info, "description", bulletin.text)
            else:
                add(info, "headline", f"{event}: disaster risk level {level} of 5 in {places}")
                add(info, "description", (
                    f"Automatic English summary of Vietnamese bulletin {bulletin.number}. "
                    f"Official disaster risk level {level} of 5. Valid until "
                    f"{bulletin.expires:%H:%M on %d/%m/%Y} (UTC+7). The Vietnamese text is authoritative."))
            if web:
                add(info, "web", web)
            pair(info, "parameter", "vn:risk-level", str(level))
            pair(info, "parameter", "vn:bulletin-number", bulletin.number)
            for province in provinces:
                area = add(info, "area")
                communes = bulletin.communes.get(province)
                # The province stays the area: bulletins name communes as the places most at risk.
                word = "đặc biệt" if vietnamese else "especially"
                add(area, "areaDesc", f"{province} ({word}: {', '.join(communes)})" if communes else province)
                pair(area, "geocode", "VN-QD19-2025", PROVINCE_CODES[province])

    ET.indent(alert)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(alert, encoding="unicode") + "\n"
