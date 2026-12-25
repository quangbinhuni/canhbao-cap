import pytest
from canhbao_cap import BulletinError, parse
from helpers import SAMPLES, as_text, load

FILES = ["bulletins.json", "held_out.json"]
REAL = [b for f in FILES for b in load(f)]


@pytest.mark.parametrize("b", REAL, ids=lambda b: b["number"])
def test_real_bulletin(b):
    if "refuse" in b:
        assert codes(as_text(b)) == {b["refuse"]}
        return
    got, want = parse(as_text(b)), b["expect"]
    assert got.number == b["number"]
    assert got.issued.isoformat() == want["issued"]
    assert got.expires.isoformat() == want["expires"]
    assert got.levels == want["levels"]
    for province, amounts in want["rain"].items():
        rain = next(r for r in got.rain if province in r.provinces)
        assert [rain.low, rain.high, rain.local] == amounts, province
    if "communes" in want:
        assert got.communes == want["communes"]
    if "warning" in want:
        assert any(want["warning"] in w for w in got.warnings)


def codes(text):
    with pytest.raises(BulletinError) as e:
        parse(text)
    return {p.code for p in e.value.problems}


BASE = as_text(load("bulletins.json")[1])  # Thanh Hóa to Huế: level 1, Quảng Trị level 2


@pytest.mark.parametrize("old, new, code", [
    ("TỪ\nTHANH HÓA ĐẾN HUẾ", "QUẢNG TRỊ VÀ BÌNH ĐỊNH", "area-unknown"),       # name used before July 2025
    ("THANH HÓA ĐẾN HUẾ", "HUẾ ĐẾN THANH HÓA", "area-unknown"),                 # range runs backwards
    ("TRÊN KHU VỰC CÁC TỈNH/THÀNH PHỐ TỪ\nTHANH HÓA ĐẾN HUẾ", "", "no-area"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 1 đến 2.", "level-unclear"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 1, Quảng Trị: Cấp 2.", "level-unclear"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 6.", "level-unclear"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 1; miền núi Quảng Trị: Cấp 2.", "level-unclear"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Quảng Trị: Cấp 2.", "no-level"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "", "no-level"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 1; Đà Nẵng: Cấp 2.", "level-outside-area"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 1; Quảng Trị: Cấp 2; Quảng Trị: Cấp 3.", "level-conflict"),
    ("Cấp 1; Quảng Trị: Cấp 2.", "Cấp 1; Cấp 2.", "level-conflict"),
    ("Tin phát lúc: 10h30", "Tin phát lúc: 16h30", "time-mismatch"),
    ("Tin phát lúc: 10h30", "", "no-time"),
    ("14 tháng 9 năm 2026", "31 tháng 9 năm 2026", "no-date"),
    ("Số: LQSL_714/10h30/DBQG", "", "no-number"),
    ("Trong 06 giờ tới, nguy cơ", "Thời gian tới, nguy cơ", "no-window"),
    ("TIN CẢNH BÁO LŨ QUÉT SẠT LỞ ĐẤT, SỤT LÚN ĐẤT DO MƯA LŨ", "TIN CẢNH BÁO LŨ", "unsupported"),
])
def test_refuses(old, new, code):
    assert old in BASE
    assert code in codes(BASE.replace(old, new))


def test_refuses_text_that_is_not_a_bulletin():
    assert codes("") == codes("Hôm nay trời đẹp.") == {"unsupported"}


def test_lists_every_problem_at_once():
    assert codes((SAMPLES / "bi-loi.txt").read_text(encoding="utf-8")) == {"level-unclear", "time-mismatch"}


def test_two_spellings_of_one_name():
    assert parse(BASE.replace("HÓA", "HOÁ")).levels == parse(BASE).levels


def test_commune_names_in_the_text_and_in_an_appendix():
    one = parse((SAMPLES / "mot-tinh.txt").read_text(encoding="utf-8"))
    assert one.communes == {"Quảng Trị": ["Đakrông", "Hướng Lập", "Lao Bảo", "A Dơi", "Khe Sanh", "Lìa", "Tà Rụt"]}
    many = parse((SAMPLES / "nhieu-tinh.txt").read_text(encoding="utf-8"))
    assert many.communes["Quảng Trị"][-2:] == ["Hướng Phùng", "Tân Lập"]
    assert many.levels == {"Hà Tĩnh": 1, "Quảng Trị": 2, "Huế": 3, "Đà Nẵng": 2}


def test_says_when_the_commune_list_was_not_read():
    assert any("not read" in w for w in parse(BASE).warnings)
