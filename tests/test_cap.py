import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
from canhbao_cap import parse, to_cap
from helpers import SAMPLES, as_text, load

NS = {"c": "urn:oasis:names:tc:emergency:cap:1.2"}
REAL = as_text(load("bulletins.json")[1])
ORDER = ["language", "category", "event", "urgency", "severity", "certainty", "effective", "expires",
         "headline", "description", "web", "parameter", "area"]


def cap(text=REAL, **kw):
    return ET.fromstring(to_cap(parse(text), **{"sender": "test@example.org", **kw}).encode())


def test_header_defaults_to_draft():
    a = cap()
    assert a.findtext("c:status", None, NS) == "Draft"
    assert a.findtext("c:sent", None, NS) == "2026-09-14T10:30:00+07:00"
    assert a.findtext("c:identifier", None, NS) == "test@example.org-20260914-LQSL_714-10h30-DBQG"


def test_each_level_has_its_own_info_with_the_right_places():
    got = {}
    for info in cap(english=False).findall("c:info", NS):
        level = info.findtext("c:parameter/c:value", None, NS)
        got[level] = [v.text for v in info.findall("c:area/c:geocode/c:value", NS)]
    assert got == {"2": ["44"], "1": ["38", "40", "42", "46"]}


def test_communes_do_not_replace_the_province():
    a = cap((SAMPLES / "mot-tinh.txt").read_text(encoding="utf-8"))
    vi, en = [i.findtext("c:area/c:areaDesc", None, NS) for i in a.findall("c:info", NS)]
    assert vi.startswith("Quảng Trị (đặc biệt: Đakrông, ") and en.startswith("Quảng Trị (especially: Đakrông, ")


def test_original_text_is_kept_and_severity_is_not_invented():
    vi, en = cap().findall("c:info", NS)[:2]
    assert vi.findtext("c:description", None, NS) == REAL.strip()
    assert "Vietnamese text is authoritative" in en.findtext("c:description", None, NS)
    assert vi.findtext("c:severity", None, NS) == vi.findtext("c:certainty", None, NS) == "Unknown"
    assert cap(severity={2: "Severe"}).findtext("c:info/c:severity", None, NS) == "Severe"


def test_elements_are_in_the_order_the_schema_needs():
    for info in cap(web="https://example.org/a?b=1&c=2").findall("c:info", NS):
        names = [e.tag.split("}")[1] for e in info]
        assert names == sorted(names, key=ORDER.index)


@pytest.mark.parametrize("kw", [{"sender": ""}, {"sender": "a b"}, {"status": "Live"}, {"severity": {1: "High"}}])
def test_rejects_values_that_cap_does_not_allow(kw):
    with pytest.raises(ValueError):
        cap(**kw)


def test_a_made_up_sample_can_never_be_actual():
    text = (SAMPLES / "mot-tinh.txt").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="sample"):
        cap(text, status="Actual")


@pytest.mark.skipif(not os.environ.get("CAP_XSD"), reason="set CAP_XSD to the path of the OASIS CAP 1.2 schema")
def test_matches_the_official_schema():
    from lxml import etree
    schema = etree.XMLSchema(etree.parse(os.environ["CAP_XSD"]))
    texts = [as_text(b) for f in ("bulletins.json", "held_out.json") for b in load(f) if "expect" in b]
    for text in texts:
        xml = to_cap(parse(text), sender="test@example.org", web="https://example.org/")
        schema.assertValid(etree.fromstring(xml.encode()))


def run(*args, **kw):
    return subprocess.run([sys.executable, "-m", "canhbao_cap", *args], capture_output=True, **kw)


def test_command_line():
    ok = run(str(SAMPLES / "nhieu-tinh.txt"), "--format", "json")
    assert ok.returncode == 0 and json.loads(ok.stdout)["province_codes"]["Huế"] == "46"
    refused = run(str(SAMPLES / "bi-loi.txt"), "--sender", "me")
    assert refused.returncode == 2 and refused.stdout == b"" and b"level-unclear" in refused.stderr
    piped = run("-", "--sender", "me", input=REAL.encode())
    assert piped.returncode == 0 and b"<status>Draft</status>" in piped.stdout
