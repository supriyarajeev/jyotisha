# Reference usage. Test report

Version 0.9.2. Tests in `backend/tests/test_sources.py` and one page test in `test_regression_browser.py`. Three invented births.

| # | Requirement | Test | What it asserts | Result |
|---|---|---|---|---|
| 1 | Every source backed interpretation has a traceable rule | `SRC 002`, 45 readings | Each life area reading lists the principle and yoga ids it applied, in order, with the chart facts used and the derivation of its label | Pass |
| 2 | Every cited rule exists in the register | `SRC 001`, `SRC 002` | The ids shown are a subset of the 22 in the register. The register holds every coded rule and every weighing principle | Pass |
| 3 | The required conditions are checked | `SRC 002` | The significator principle appears only when a separate significator exists. The influence principle is absent only when no benefic, Saturn or Mars touches the house. The divisional principle appears only when that chart confirms or tempers. A yoga appears only with the facts that met its condition | Pass |
| 4 | An incomplete rule cannot be presented as established | `SRC 002`, `SRC 006` | A yoga the audit rates partly met, not established or not evaluated never enters a reading's rules, and is never named in the reading. It is listed as considered and not relied on | Pass |
| 5 | Life Areas and Ask Jyotisha use the same library | `SRC 004` | Provenance, principles, label and text are identical from both routes for four areas | Pass |
| 6 | Different charts retrieve different evidence | `SRC 003` | The three charts give three different sets of principles across the 15 areas, and at least 40 distinct sets of chart facts | Pass |
| 7 | No invented placements, Dasha periods, citations or Sanskrit | `SRC 005`, 69 answers | Every "planet is in sign in the nth house" statement matches the chart. No text name, chapter, verse or shloka appears. No Devanagari appears. Includes three questions that ask for a verse or a text by name | Pass |
| 8 | An answer cites no source it did not retrieve and use | `SRC 001`, `SRC 002` | A citation can be shown only for a rule marked verified with all four fields filled. No rule is so marked, and every reading's source list is empty | Pass |
| 9 | The register makes no unverified claim | `SRC 001` | Every unverified rule has empty source, edition, chapter and verse, and translator. All six texts are marked planned with no edition | Pass |
| 10 | The engine uses the documented libraries | `SRC 007` | `/v1/sources` reports the Swiss Ephemeris version actually imported. A chart record shows the same version, the JPL based files, Lahiri and the mean node | Pass |
| 11 | Positions against an independent reference | `HZN 001`, 21 longitudes | Within 0.2 arcsecond of NASA JPL Horizons. Measured largest 0.088 | Pass |
| 12 | The Methodology page states used against planned, and no bibliography sits on the homepage | `SRC 008` | Five groups in order. Six texts each marked planned. "0 of its 22 interpretive rules". Two validations marked not yet done. No claim of expert review or scientific validation | Pass |
| 13 | The disclosure shows only what the reading applied | `E2E 008` | The list in "Traditional principles behind this reading" equals the reading's own principle ids. No verified marker. Closed by default | Pass |

Earlier tests that still guard the same ground. `test_regression_api` and `test_refinement` forbid text names, chapter and verse in any answer. `MODE 002` forbids them in the technical view. `LIFE 004` checks the website and both reports say the same thing.

Full suite result is in `END_TO_END_TEST_REPORT.md`.

## Not tested

| Item | Reason |
|---|---|
| Any rule against a classical passage | No text was consulted |
| Jagannatha Hora and Parashara's Light | Programs not available |
| `/v1/sources` on production | Exists from version 0.9.2, not yet deployed |
| A language model inventing content | There is no language model. The tests above check the fixed rules instead |
