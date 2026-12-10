# Unified, personalised interpretation. Regression test report

Version 0.10.0. Run on December 10, 2026 in the development workspace. Every figure below is from a real run.

## 1. Result of the complete suite

| Measure | Value |
|---|---|
| Tests collected | 1,199 |
| Passed | 1,198 |
| Failed | 0 |
| Skipped | 1 (the hand entered reference set, which is still empty) |
| Run time | 394 seconds |
| Previous release (0.9.2) | 1,165 passed, 0 failed, 1 skipped |
| New tests | 33 (31 in `tests/test_interpret.py`, 2 browser cases of INT 014) |

The per test table is in `END_TO_END_TEST_REPORT.md`, generated from the pytest result file.

## 2. Charts used

All births are invented. No real person's details are used anywhere.

| # | Date | Time | Place | Rising sign |
|---|---|---|---|---|
| 1 | 1990-01-15 | 06:30 | Bengaluru | Dhanu |
| 2 | 1975-06-15 | 12:00 | Chennai | Simha |
| 3 | 1985-03-02 | 09:15 | New York | Mesha |
| 4 | 1996-02-29 | 23:58 | London | as calculated |
| 5 | 1990-01-01 | 12:00 | Chennai | as calculated |

In addition 140 random charts (three seeded sets of 60, 40 and 40) are used for the strength, synthesis and wording checks.

## 3. New tests

| ID | What it proves | Result |
|---|---|---|
| INT 001 | One interpretation object per chart, with version, date and fingerprint. 15 areas, each with all six parts filled. Overview names the rising sign and birth star | Pass on 5 charts |
| INT 002 | Every established yoga has every part. Every house and sign the reading states matches the chart. No planet is named that does not take part | Pass on 5 charts |
| INT 003 | The same yoga in two charts shares its traditional meaning and differs in chart meaning, life expression, conclusion and timing | Pass |
| INT 004 | No yoga with a combust, debilitated or badly housed planet is ever "well supported". A weak planet always gives "weakened". Combustion and a demanding house are explained by their effect. All three tiers occur | Pass on 65 charts |
| INT 005 | A planet in several yogas is named once in the synthesis as one strength, and each affected yoga says so | Pass on 45 charts, 5 or more cases found |
| INT 006 | Partly formed yogas state the unmet condition. Unevaluated ones say they were not evaluated | Pass on 5 charts |
| INT 007 | Career, wealth, marriage and parents each use their own framework. No two areas of a chart share a reading. Every area gives dated timing | Pass on 3 charts |
| INT 008 | The same area reads differently in each of the 5 charts | Pass |
| INT 009 | Chart API, area API, Ask Jyotisha, Essential PDF and Comprehensive PDF carry the same yoga conclusions, statuses, overview and area assessments | Pass on 3 charts |
| INT 010 | None of six "not verified" phrasings appears in any reading, answer or report. The product level qualification appears once per report | Pass on 3 charts |
| INT 011 | "What about the next period?" keeps the subject (none, career, yogas). A subject named in the question still wins | Pass |
| INT 012 | Simple explanation, Explore my chart and Technical interpretation agree on every yoga and status, and differ in content | Pass |
| INT 013 | Same chart gives the same interpretation. No overselling words, no broken grammar, every sentence starts with a capital, on 40 random charts | Pass |
| INT 014 | Overview shows the synthesis under the identity card at the same width. Its button leads to the yoga readings in the engine's order with the engine's status labels | Pass at 390 px and desktop |

## 4. Existing tests changed

| Test | Change | Reason |
|---|---|---|
| AREA 001, E2E life area checks | three headings became seven | six part structure |
| AREA 002 | the Saturn line is now looked for under Challenges | moved from the narrative to its own part |
| E2E yoga card check | six part reading, rule one level down, "Partly formed" label | yoga rebuild |
| REG 051 | table of conditions replaced by per yoga reading and reasoning sections | yoga rebuild |
| MODE 005, MODE 006, MODE 007 | new mode labels. Yogas now have both extra modes | brief |
| PDF 002, PDF 003, E2E 014, REP 001 | page limits 5 to 6 and up to 38, new headings | longer reports |
| Full reading test | first block is the overview synthesis, last is the yoga synthesis | one engine |

No test was removed.

## 5. Defects found by the new tests and fixed before release

1. A Parivartana reading began with a lower case "the Moon". Found by INT 013.
2. The Overview said "Raja Yoga leads. Raja Yoga is the leading combination". Reworded.
3. A status pill used a warm colour outside the palette. Found by DES 001.
4. The Essential report left most of a page empty after the period table. Page order changed so the summary is page 2.
5. "sub period" appeared in plain text where the product says Antardasha. Found by an existing wording test.
6. Ages in a marriage timing line printed with four decimals. Rounded.

## 6. Checked by eye

Screenshots of the yoga card on desktop, the career reading at 390 px, page 2 of the Essential report and page 31 of the Comprehensive report were inspected. Layout, spacing and reading order are sound. No sideways scroll and no console errors at either size.

## 7. Not tested

1. Production. Nothing here has run on the live site, because this version is not pushed yet.
2. Safari, Firefox and physical phones. The browser tests use Chromium.
3. Review of the wording by a practising astrologer.
4. Comparison of yoga detection with Jagannatha Hora or Parashara's Light.
5. Reading time and comprehension with real users. The Comprehensive report grew by about 7 pages.
