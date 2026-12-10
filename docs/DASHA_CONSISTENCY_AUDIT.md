# Dasha consistency audit, version 0.8.0

## The figures raised in the brief

The owner's chart was recalculated privately. Its birth details are not recorded here because the repository is public.

| Figure in the downloaded PDFs | Recalculated | Verdict |
|---|---|---|
| Janma Nakshatra and Pada | Moon at 277°51′32″ sidereal, Uttara Ashadha Pada 4, lord Sun | Correct |
| First Mahadasha | Sun | Correct. The Nakshatra lord starts the sequence |
| Balance at birth 0 years 11 months 16 days | 16.06 percent of 6 years remains, 351.9 days | Correct |
| First Mahadasha shown as beginning the day after the birth date | The birth instant falls on the next calendar day in UTC, and Dasha dates were printed as UTC dates | Display defect. Fixed |
| Rahu Mahadasha ends 22 October 2044 | 22 October 2044, 19.08 UTC | Correct |
| Rahu Antardasha ends 5 July 2029 | 5 July 2029, 11.20 UTC | Correct |
| Gaps or overlaps | None at any level | Correct |

## The defect and its fix

The first row of the Mahadasha table started from the birth instant expressed as a UTC date. For an evening birth west of Greenwich that is one day after the birth date printed at the top of the same page. The first row now starts from the birth date as entered. All later boundaries remain UTC dates, and the reports say so. Test DAS 002 covers an evening birth in New York in all three PDFs.

No calculation changed.

## Conventions

Year of 365.25 days. Boundaries held as exact instants in UTC. Each period begins at the instant the previous one ends. `verify_export` refuses to print a report if any boundary at Mahadasha or Antardasha level fails to meet its neighbour.

## Naming of levels

Mahadasha, the major period. Antardasha, the sub period. Pratyantardasha, the sub sub period. The label "Current Dasha" is no longer used in the reports. The Kundali has separate boxes for the current Mahadasha and Antardasha.

## One source

The website, the three PDFs, the API and Ask Jyotisha all read `bundle["dasha"]` and `bundle["running"]`, produced by `dasha.py`. No date is produced by text generation.

## Remaining

On the website, dates in the Dasha tab are UTC and labelled so. A boundary can therefore read one day later than the local date for births and readers west of Greenwich.
