# Accuracy on real bulletins

20 bulletins of the National Center for Hydro-Meteorological Forecasting, October 2025 to October 2026. An AI assistant typed the text from the PDF pages on 25 December 2026. **No person has compared it with the PDFs yet.**

| Set | Bulletins | Hazard, area, level and time | Rain | Communes written in the text |
| --- | --- | --- | --- | --- |
| Used while writing the reader | 7 | 7 of 7 | 7 of 7 | none in this set |
| Unseen, round 1 | 8 | 7 of 7, and 1 refused as intended | 6 of 7 | 1 of 2 |
| Unseen, round 2, after the fixes | 5 | 5 of 5 | 5 of 5 | 1 of 1 |

What round 1 found:

- LQSL_810 writes "tỉnh Đắk Lắk có mưa 30-50mm". The words "có mưa" were not expected, so the rain was left out, with a warning. Fixed.
- LQSL_407 lists communes in one line for each province. They were missed **without a warning**. Fixed, and a missed list now always gives a warning.
- LQSL_396 covers "các tỉnh Bắc Bộ" (the northern provinces) and does not list them. It is refused.

What the reader noticed in a bulletin: LQSL_611 gives rain for Lào Cai, which its title does not name. The reader warns and keeps the title's area.

Limits: 20 bulletins are few, 14 of the 19 that are read have only level 1, and all come from one office. Communes in the appendix table (17 of the 20) are not read. The bulletins were found by web search, not drawn at random.
