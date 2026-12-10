# Reports. Content quality review

Version 0.9.0. Report template version 5.

## 1. What changed in each report

| Report | Change | Pages, three review charts |
|---|---|---|
| Traditional Janma Kundali | None. One page, factual, no life area text | 1 |
| Essential Janma Patrika | New table, Sixteen areas of life in brief, one row per area with label and takeaway, and the general note once. Wording of period readings updated | 4, 5, 5. Was 3 |
| Comprehensive Janma Patrika | Life area pages rebuilt. Three parts per area, then the reasoning in smaller type. A house and its lord are set out once and later areas point back. Shared principles printed once. The illustration under each area is removed | 27, 29, 29. Was 21 |

The Comprehensive report is longer because each area now carries a written synthesis and its reasoning, where before it carried lists. The label on the Downloads tab now reads About 4 pages and About 28 pages.

## 2. Checks, by test

| Check | Test | Result |
|---|---|---|
| Essential holds a row for all 16 areas and none of the full reasoning | `PDF 003` | Pass |
| The general note appears once in each report | `PDF 003`, `REP 001`, `LIFE 004` | Pass |
| Comprehensive. Each area has What to take away and The traditional reasoning, 15 of each | `REP 001` | Pass |
| A house and its lord are set out once. Later areas say "Details are under" | `REP 001` | Pass |
| Shared principles printed once | `REP 001` | Pass |
| No part heading left without content | `REP 001` | Pass |
| No page nearly empty | `PDF 002` | Pass |
| Label, takeaway and opening sentence match the website for all 15 areas, on three charts | `LIFE 004` | Pass |
| None of the distant phrasings appears in either report | `LIFE 004`, `REP 001` | Pass |
| All 13 divisional charts, positions and Dasha tables unchanged | `PDF 002`, `KUN`, `ESS`, `VAR` groups | Pass |

## 3. Read by eye

| Item | Finding |
|---|---|
| Essential, page 3, chart A | Table fits the page width. Labels wrap to two lines where needed. The note sits under the table |
| Comprehensive, first two life areas, chart A, as extracted text | Reads in order. Represents, suggestions, takeaway, reasoning. No repeated paragraph |

Not read by eye. The remaining pages of the Comprehensive report, and both reports for charts B and C beyond page counts.

## 4. Wording across the product

| Item | Count |
|---|---|
| Uses of the word "tradition" in the application code before | 158 |
| After | 9. Five are field names or comments. Four are in method or learning text, such as "an ancient Indian knowledge tradition" |
| Takeaway lines rewritten by hand, 15 areas by 4 levels | 60 |
| Sentences corrected by hand after reading live output on three charts | About 10 |

Replacements follow the brief. "Tradition expects" became direct statements such as "Your chart is well set up for work". "Tradition reads this as" became "This is associated with". Method statements keep "Jyotisha" as the subject, for example "Jyotisha does not name a date".

Checked by `WRITE 001` over 30 questions on three charts, and by `LIFE 004` over both reports.

## 5. Known gaps

| Gap | Detail |
|---|---|
| Essential page count varies between 4 and 5 | Depends on the chart. Already recorded as K 17 |
| Planet, Dasha and yoga answers were reworded, not restructured | Their structure was already short. The two view switch added in 0.8.6 covers depth |
| The Comprehensive report repeats a planet's influence sentence when two areas share a house | Each is worded for its own area, so the sentences differ, but the underlying fact is the same |
| No practising astrologer has reviewed the text | Stated in the method section of each report |
