# Second review. Interpretation quality

Version 0.12.0. Interpretation version 7. PDF template 8. Works from 0.11.0. The structure of the Essential report and the visual design are unchanged.

## 1. What the review asked for and what was done

| # | Request | Change | Where |
|---|---|---|---|
| 1 | Synthesise factors into a personal pattern, do not translate placements one by one | A pattern is printed only when several independent factors agree. 15 patterns exist (4 temperaments, 3 ways of acting, 8 cross factor traits such as needing security before taking a risk). The evidence for each is recorded and not printed | `personal.patterns` |
| 2 | Replace abstract lines such as "A dependable base" | 45 lines written for one area each, saying what a sound, a delayed and a strained area looks like in daily life. 12 lines for the inner life reading. The four phrases quoted in the review no longer occur | `SOLID`, `SLOW`, `HARD`, `KETU_IN` |
| 3 | Life areas without repeated technical text in the Comprehensive report | The main section carries the reading only. All chart evidence moved to a technical appendix at the end | `report.py` |
| 4 | Age shapes the reading from the first sentence | Under 18, career opens with aptitudes, relationships with friendship, marriage with loyalty in general, children with creativity and play, money with attitude to saving and sharing. No adult sentence is used and then qualified. The period reading uses its own wording for school, family, friends and confidence | `personal._career` and others, `CHAPTER_YOUNG` |
| 5 | No over specific career or spouse descriptions | Career gives an aptitude. Named fields appear only when several factors agree. A partner is described only when the 7th house, a planet in it and the marriage chart agree. Otherwise the report says the evidence is not enough | `_career`, `_marriage` |
| 6 | Dasha with primary and secondary influences apart | A period is tied to an area only through that area's houses (their rulers and occupants). A natural significator alone no longer counts. At most two areas are named as directly in play | `personal.area`, `personal.periods` |
| 7 | Yogas lead with practical significance | Each yoga opens with what it means for the person, then how strongly it is likely to show. The traditional definition, the reason it forms, the rule and the conditions sit behind "Explore the astrological reasoning" and in the appendix | `interpret.SIGNIF`, yoga card, `report.py` |
| 8 | Do not repeat planetary strength analysis across yogas | A planet's condition is explained under the first yoga it enters. Later yogas refer back in one line | `interpret.yogas` |
| 9 | Comprehensive report with less repetition on pages 16 to 31 and 33 to 36 | See section 2 | |

## 2. Measured, 0.11.0 against 0.12.0

Averages over 5 invented charts, from `backend/tools/measure_reading.py`.

| Measure | 0.11.0 | 0.12.0 |
|---|---|---|
| Comprehensive, words in the life areas section | 11,205 | 2,770 |
| Comprehensive, house references in the life areas section | 232 | 0 |
| Comprehensive, planet names in the life areas section | 440 | 22 (period names in timing lines) |
| Comprehensive, pages | 35.8 | 34.6 |
| Essential, pages | 4 | 4 |
| Essential, technical tokens per 100 words | 0.7 | 0.6 |
| Essential, sentences repeated inside one report | 0.2% | 0% |
| Essential, sentences shared between two different charts | 29.1% | 27.9% |
| Charts whose overall nature includes at least one multi factor pattern | 0% | 98% of 200 random charts |

The evidence removed from the life areas section is not lost. It is in the appendix, in full.

## 3. Example, the same 13 year old

0.11.0, career.

> It is early to speak of a career. The interests your chart points toward are arts, design, entertainment and luxury goods, and they are worth exploring as you grow.

0.12.0, career.

> Your aptitudes lean toward design, the arts and making things pleasing. You tend to do well by seeking agreement, ease and what is pleasing, and you are likely to enjoy activities that let you work that way.

0.12.0, relationships.

> At your age this is about friendship and how you attach to people. You make friends easily and are generous with affection.

0.12.0, current period.

> Until July 6, 2033, the broad chapter of your life is about friends and goals, meaning your circle, teams and things you are working toward.

## 4. The editorial test applied

Each of the five questions in the review was turned into a check that runs on every build.

| Question | Check |
|---|---|
| Meaningful about the person | no sentence in the main reading names a house number, sign or degree (PER 001) |
| Specific to the horoscope | the same area reads differently in at least 4 of 5 charts (PER 004). Patterns differ between people (PER 008) |
| Everyday expression | every area carries an everyday line. The abstract phrases quoted in the review are banned (PER 009) |
| Adds something new | no observation repeats across areas in one chart (PER 004). No yoga repeats a planet's condition (PER 009) |
| Supported by the chart | patterns need several agreeing factors (PER 008). Named fields and partner descriptions need converging evidence (INT 007, PER 006) |

## 5. What is still not achieved

1. **A reading written by a person or a language model.** Every sentence still comes from a fixed table. Two different people share about 28% of whole sentences in the Essential report. The synthesis is real in that it chooses which sentences apply from combinations of factors, but it cannot produce a sentence nobody wrote in advance. This is the ceiling of a rule based product. Going past it needs an outside model, which would send chart data off the server.
2. **Planet influence lines.** "At work, progress tends to come in steps" is the same sentence for every area, with the opening words changed. These nine lines are the most repeated text left.
3. **Cross factor patterns cover temperament only.** The 15 patterns describe overall nature. Life areas combine fewer factors (two to four each).
4. **Life stage.** Under 18 is handled in depth. Young adults and older people differ only in the period reading.
5. **Review.** No astrologer has reviewed the new sentences, and nothing is verified against a classical source.
6. **Planet and divisional chart pages.** Unchanged in this round.

## 6. Regression test result

Run on December 10, 2026 in the development workspace.

| Measure | Value |
|---|---|
| Tests collected | 1,208 |
| Passed | 1,207 |
| Failed | 0 |
| Skipped | 1 (the hand entered reference set, still empty) |
| Run time | 381 seconds |
| Previous release (0.11.0) | 1,205 passed, 0 failed, 1 skipped |

New tests. PER 008 (patterns need several agreeing factors, their evidence is kept and not printed, different people get different patterns, 125 charts). PER 009 (the abstract phrases are gone, a period is tied to an area only through its houses, at most two areas are named as in play, no yoga repeats a planet's condition, 35 charts). PER 002 was rewritten for a 13 year old and now checks that ten adult phrases never appear in a young person's reading.

Checked by eye. Pages 2 and 3 of the Essential report for an invented 13 year old.

Not tested. Production, Safari, Firefox, physical phones, and review of the wording by an astrologer or by readers.

One thing seen and left. For a young person the Home and Travel areas still use sentences written with adults in mind, such as property being held for the long term.
