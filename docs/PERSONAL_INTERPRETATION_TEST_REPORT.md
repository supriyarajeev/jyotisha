# Personal interpretation overhaul. Regression test report

Version 0.11.0. Run on December 10, 2026 in the development workspace. Every figure is from a real run.

## 1. Complete suite

| Measure | Value |
|---|---|
| Tests collected | 1,206 |
| Passed | 1,205 |
| Failed | 0 |
| Skipped | 1 (the hand entered reference set, still empty) |
| Run time | 417 seconds |
| Previous release (0.10.0) | 1,198 passed, 0 failed, 1 skipped |

The per test table is in `END_TO_END_TEST_REPORT.md`.

## 2. Charts used

All births are invented. Five fixed charts with different rising signs, one of them a 14 year old (born 2012), plus births in 1950 and 1985 for the life stage test, and 380 random charts across the lordship, wording and density tests.

## 3. New tests

| ID | What it proves | Result |
|---|---|---|
| PER 001 | On 45 charts the default reading contains no house number, no sign name and no degree. Life area text names no planet. None of 7 generic phrases appears. The placements are still present one level down. Planet readings carry no placement either | Pass |
| PER 002 | A 14 year old is told it is early to speak of a career, that marriage and children are later themes with no timing, and that the period falls in the school years. Their strengths are not described through adult life. Adult and elder charts read differently | Pass |
| PER 003 | House lordship is recomputed independently for all 12 rising signs on 300 charts. Every lord named in a Viparita Raja Yoga reading matches. Pisces rising never names the Sun as 8th or 12th lord. 100 or more statements checked, all 12 rising signs seen | Pass |
| PER 004 | Inside one chart no observation repeats across areas. The same area reads differently in at least 4 of 5 charts. Two charts share under 35% of whole sentences (measured 29%) | Pass |
| PER 005 | A new engine version or a new date is never answered from an old copy | Pass |
| PER 006 | With the career chart removed, no claim is made from it and the rest of the reading is unchanged | Pass |
| PER 007 | The Essential report is 4 or 5 pages. After page 1 it has no house number, degree or Nakshatra, no generic phrase, and over 60% of its words are personal interpretation | Pass on 3 charts |

## 4. Tests rewritten

| Test | Change |
|---|---|
| INT 001, 007, 009 | new section names, optional parts, overview and period sections compared across API, Ask and both PDFs |
| INT 014 | Overview headings, the life chapter card above the date tables on the Dasha page, the planet card lead |
| PDF 003 | the Essential report's four parts. Checks that the positions table and period tables are gone from it |
| ESS 001 to 004 | the period tables are now checked in the Comprehensive report, where they moved |
| DAS 002, EXP 001, E2E 014 | the Essential report is no longer expected to carry every planet's degree |
| AREA 001, AREA 002, PLN 002, PLN 003, TIM 002, TAX 001, REG 051, E2E 008 and four tests in `test_consult.py` | the placement is looked for in the reasoning and its absence is asserted in the main text |

No test was removed. The seven PER tests are new.

## 5. Defects found and fixed during the work

1. Viparita Raja Yoga named the wrong house lord in 50 of 169 charts with that yoga. Fixed and held by PER 003.
2. A takeaway read "The thing to work on is progress tends to come in steps". Task phrases are now nouns.
3. The word "goodwill" tripped the rule against "will" in a takeaway. Reworded.
4. The summary page repeated sentences from the life areas page (11.2% of sentences). Now 0.2%.
5. The life areas page ran over by one area. Type tightened. 26 of 30 random charts give 4 pages, 4 give 5.
6. When Moon sign and rising sign are the same, the same three adjectives were printed twice.

## 6. Checked by eye

Pages 2 to 4 of the Essential report for one chart before and after. The new pages read as prose about the person, the timeline is legible, and nothing overlaps.

## 7. Not tested

1. Production. This version is not pushed yet.
2. Safari, Firefox and physical phones.
3. Whether readers find the new wording accurate. No astrologer or user has reviewed it.
4. Any comparison with Jagannatha Hora or Parashara's Light.
