# canhbao-cap

Turns Vietnamese flash-flood and landslide bulletins into [Common Alerting Protocol](https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html) (CAP 1.2) messages, or JSON.

[Bản tiếng Việt](README.vi.md)

> **Alpha, December 2026.** It has no known users yet. It does not forecast anything and does not replace official warnings. In an emergency, follow the official bulletin and local authorities.

## Why

Vietnam's National Center for Hydro-Meteorological Forecasting publishes flash-flood and landslide bulletins as PDF pages. Warning software elsewhere exchanges CAP messages. Every project that wants to use the bulletins has to read them on its own, and the risk level is easy to get wrong: "Cấp 1; TP. Đà Nẵng: Cấp 2; TP. Huế: Cấp 3" means level 1 everywhere except two cities.

This library does that one step, with tests on real bulletins. **It refuses a bulletin when the hazard, area, level or time is unclear. It does not guess.**

## Use it

Python 3.10 or later, no other packages.

```sh
pip install .
canhbao-cap samples/nhieu-tinh.txt --sender you@example.org
canhbao-cap samples/nhieu-tinh.txt --format json
```

```python
from canhbao_cap import BulletinError, parse, to_cap

try:
    bulletin = parse(text)
except BulletinError as e:
    print(e.problems)      # every reason, for example level-unclear
else:
    bulletin.levels        # {'Hà Tĩnh': 1, 'Quảng Trị': 2, 'Huế': 3, 'Đà Nẵng': 2}
    bulletin.warnings      # smaller doubts, for example a commune list that was not read
    xml = to_cap(bulletin, sender="you@example.org")
```

## Choices you should know about

- **Status is `Draft`** until you pass `status="Actual"`. A person should decide that.
- **Severity is `Unknown`** unless you pass your own mapping, such as `severity={2: "Severe"}`. I know of no official mapping from Vietnam's five risk levels to CAP. The level is always in the `vn:risk-level` parameter.
- **`sender` is you**, whoever publishes the CAP message. Do not name the forecasting center.
- **`sent` is the time of the bulletin**, so the same bulletin always gives the same message.
- **Certainty is `Unknown`**, because the bulletins speak of a risk ("nguy cơ") and give no probability. **Urgency is `Expected`**, my reading of "in the next hours".
- The full Vietnamese text is kept in `description`. The English block is a short automatic summary.
- Provinces carry the official codes in force since July 2025 (Decision 19/2025/QĐ-TTg).

## What it cannot do yet

- Other bulletins: river floods, heavy rain, storms.
- PDF files. You have to supply the text.
- Commune lists in the appendix table. It says so in `warnings`. Communes written in the text are read.
- Regions such as "các tỉnh Bắc Bộ". It refuses them, because the bulletin does not list the provinces.
- Commune codes, map polygons, and update or cancel messages.
- Groups of communes separated by semicolons seem to mean different degrees of risk. The names are kept, the grouping is not.

[ACCURACY.md](ACCURACY.md) shows how it did on 20 real bulletins, including what it got wrong the first time.

## Test

```sh
pip install -e ".[test]"
pytest
CAP_XSD=/path/to/CAP-v1.2.xsd pytest   # also checks every message against the OASIS schema
```

## Help wanted

A bulletin that is refused or read wrongly is the most useful report. Please give its number or link and what you expected. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Who

Hoang Anh Vu, lecturer in environmental science, Quang Binh University, Vietnam. This is an individual project, not a service of the university or of any government agency. The first version was written with an AI coding assistant. It grew out of [Cảnh Báo Thiên Tai Bão Lũ](https://github.com/quangbinhuni/bao-lu-ban).

MIT license.
