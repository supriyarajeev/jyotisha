# Refinement report, version 0.6.0

Branch `refinement`, built on `main` at `b14d120`. Date 9 December 2026. No calculation convention changed in this round.

## 1. What was asked and what was done

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1 | Positioning without a regional label. Tagline "Your Vedic birth chart, understood in depth." | Done | POS 001, POS 002, E2E 001 |
| 2 | Palette of midnight indigo, cool ivory, muted jade, antique gold, stone. No gradients, glow, warm tones or emoji | Done | DES 001, DES 002 |
| 3 | Credit "Developed by Supriya Rajeev", small, regular weight, muted | Done | DES 003, E2E 001 |
| 4 | No beta, prototype or assistant labels. Consultation named Ask Jyotisha | Done | POS 001, E2E 009 |
| 5 | Calculation engine untouched. Conventions shown on the Methodology page and in Settings | Done | REF 001, 781 earlier tests unchanged in result, E2E 012 |
| 6 | Birth identity with correction and recalculation, and a table of what an uncertain birth time changes | Done | E2E 003, CHT 003 |
| 7 | Rāśi chart as centrepiece. House numbers, degrees, Lagna mark, retrograde marks, planet panel, enlarged view | Done | E2E 004, E2E 005, CHT 001, CHT 002, MOB 001 |
| 8 | Dasha timeline. Current three levels with exact dates. Any period explained from the chart | Done | E2E 007, DAS 001 |
| 9 | Sixteen life areas. Houses and lords, placements, supports, strains, divisional evidence, timing, synthesis, limits | Done | AREA 001, AREA 002, E2E 008 |
| 10 | Ask Jyotisha answers on houses, planets, Navamsa, Dasha, disagreement and the rule applied, with follow up context | Done | ASK 001 to ASK 003, E2E 009 |
| 11 | One page landscape Kundali PDF on US Letter and A4, in royal blue and white | Done | KUN 001 to KUN 003, E2E 013 |
| 12 | Full report with all 13 divisional charts, each with purpose, relation to D1 and birth time limit. Table of contents, page numbers, birth details in the header | Done | PDF 002, PDF 004, VAR 001, VAR 002 |
| 13 | Two page report and single chart downloads | Done | PDF 001, PDF 003, PDF 004, E2E 014 |
| 14 | Phone first. 320, 360, 375, 390, 414 and 430 pixels, phone landscape, tablet, desktop | Done | MOB 001 at nine viewports |
| 15 | Privacy statements true | Unchanged and still tested | `test_privacy.py` |

## 2. The four PDF downloads

| Download | Pages | Content |
|---|---|---|
| Kundali, the primary download | 1, landscape | D1 chart with degrees, legend, current Mahadasha and Antardasha with time remaining, Moon details, Lagna details, positions table, nine Mahadashas, nine Antardashas, conventions, date prepared |
| Full report | 15 for the reference birth | Contents, birth identity, D1 and D9, positions, Dasha, all 13 divisional charts, sixteen life areas, method and limits |
| Rāśi and Navamsa | 2 | Birth identity, D1 and D9, positions, Dasha summary |
| One chart | 1 | The chosen divisional chart, its purpose, placements beside D1, calculation rule and birth time limit |

All four read the same bundle the screens read. KUN 002 checks every position row, every chart label and every Dasha row of the Kundali against the API. PDF 002 checks all 130 cells of the divisional summary table against the API.

D27, D40 and D45 are not implemented in the engine and are therefore not offered. The full report says so.

The birth time limit of each divisional Lagna is computed exactly as arc to the nearest boundary where its sign changes (`vargas.degrees_to_change`, VAR 002). The conversion to clock time uses the average of one degree every four minutes and is labelled as an average.

## 3. Canonical values for the reference birth

15 January 1990, 06.30, Bengaluru. Lahiri, mean node, whole sign houses, year of 365.25 days.

| Item | Value |
|---|---|
| Lagna | Dhanu 26°08′, Purva Ashadha Pada 4 |
| Moon | Simha 18°01′, Purva Phalguni Pada 2, lord Venus |
| Venus | Makara 07°14′, retrograde |
| Rahu and Ketu | Makara 23°59′ and Karka 23°59′ |
| Mahadashas | Venus to 2 January 2003, Sun to 2009, Moon to 2019, Mars to 2 January 2026, Rahu to 3 January 2044 |
| Running on 9 December 2026 | Rahu Mahadasha, Rahu Antardasha to 14 September 2028 |

A different program can show different figures for the same birth without either being miscalculated. Measured with this engine.

| Setting changed | Effect on this chart |
|---|---|
| True node in place of mean node | Rahu and Ketu move to 22°50′. Nothing else moves |
| Raman ayanamsha | Every position moves by about 1°27′. Venus 08°40′. The Sun Mahadasha starts 1 November 2000 |
| Krishnamurti ayanamsha | Every position moves by about 6′. The Sun Mahadasha starts 10 November 2002 |
| Dasha year of 360 days | Positions unchanged. Every Dasha date after birth falls earlier, by about 5 days for each year elapsed |

The reference image named in the brief was not attached, so no line by line comparison with it was possible. If its Venus, node or Dasha figures differ from the table above, the settings in the second table are the first things to compare.

## 4. Test results

Generated list in `END_TO_END_TEST_REPORT.md`.

| Measure | Count |
|---|---|
| Collected | 871 |
| Passed | 870 |
| Failed | 0 |
| Skipped | 1, the empty hand entered reference set |
| Could not be run | 6, listed in the generated report |

Hand run walk through of 14 screens at 9 viewports. 0 console errors, 0 failed requests, 0 screens that scroll sideways, 9 of 9 Kundali downloads valid.

## 5. Files changed

| Module | Change |
|---|---|
| `backend/jyotisha/report.py` | Rewritten. Kundali sheet, full report, two page report, single chart. Embedded Source Serif 4 |
| `backend/jyotisha/fonts/` | New. Two static fonts for the PDFs and the licence |
| `backend/jyotisha/vargas.py` | Guide for each chart, exact distance to the next sign change, three spellings |
| `backend/jyotisha/insight.py` | New. Planet profiles, period explanations, birth time sensitivity |
| `backend/jyotisha/consult.py`, `reading.py` | Chart specific area readings, house and Navamsa answers, Jyotisha terms for periods |
| `backend/jyotisha/api.py` | `/v1/area`, `/v1/areas`, `/v1/period`, report kinds, paper size, single chart |
| `backend/jyotisha/config.py` | Tradition label `parashari` |
| `backend/jyotisha/web/` | `index.html`, `styles.css` and `app.js` rewritten. Self hosted fonts |
| `backend/tests/` | `test_refinement.py` new. `test_regression_browser.py` rewritten. Others updated |
| Documents | README, USER_GUIDE, TESTING, DEPLOYMENT, CALCULATION_CONVENTIONS, LICENSING, this report, generated test report, `openapi.json` |

## 6. Open items after this round

| ID | Severity | Item |
|---|---|---|
| R 01 | High | No practicing astrologer has reviewed the readings, and no rule carries a verified classical citation. The product says so on the Methodology page and in the reports |
| R 02 | Medium | The Kundali follows the written description of the reference sheet. The image itself was not available for comparison |
| R 03 | Medium | PDFs were opened in Chrome with phone viewports. They were not opened on a physical iPhone or Android phone |
| R 04 | Medium | Yogas are present or absent. Cancellation rules such as Neecha Bhanga and grading of strength are not implemented |
| R 05 | Medium | Free hosting sleeps after about 15 minutes, so the first visit can wait up to a minute |
| R 06 | Low | Text inside a chart drawn 300 pixels wide is 9 to 11 pixels tall. Planet abbreviations are 13 pixels or more. The Enlarge chart button and the positions list give the same data at full size |
| R 07 | Low | Planet buttons inside the chart are 25 to 30 pixels on the narrowest phones. Every planet is also a 44 pixel row in the positions list |
| R 08 | Low | Fingerprints differ from version 0.5.0 because the tradition label changed. Chart values are identical |
| R 09 | Low | A birth with no known time is not supported. A best estimate must be entered, and the sensitivity table shows what depends on it |
| R 10 | Low | Safari and Firefox were not tested |
| R 11 | Low | The site carries no link to its source code. The Swiss Ephemeris licence asks an operator to offer the source to users |
