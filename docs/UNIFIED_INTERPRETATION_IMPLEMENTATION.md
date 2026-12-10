# Unified, personalised interpretation. Implementation report

Version 0.10.0. Interpretation version 5. PDF template 6.

This report covers three briefs handled as one piece of work. A product wide requirement for personalised interpretation in every feature, the P0 requirement for one interpretation shared by every feature, and the rebuild of yoga interpretation.

## 1. What was asked and what was built

| # | Requirement | Status | Where |
|---|---|---|---|
| 1 | One canonical interpretation object with a version | Done | `backend/jyotisha/interpret.py`, `build()` |
| 2 | Overview, Life Areas, yogas, Ask Jyotisha and both PDFs read from it | Done | `api.py`, `consult.py`, `modes.py`, `report.py`, `web/app.js` |
| 3 | Life Areas in six parts | Done | `interpret._area`, 15 areas, the sixteenth (timing) keeps its own shape |
| 4 | Area specific reasoning (career, wealth, marriage, parents and others) | Done | `interpret._domain` |
| 5 | Every established yoga explained for this chart in six parts | Done | `interpret.yogas` |
| 6 | Chart wide yoga synthesis with no double counting | Done | `yogas()["synthesis"]` |
| 7 | Partly formed and unevaluated yogas say what is missing | Done | `yogas()["partial"]`, `["not_evaluated"]` |
| 8 | Reasoning collapsed under "Explore the astrological reasoning" | Done | yoga card, PDF small type |
| 9 | Ask Jyotisha keeps context for "What about the next period?" | Done | `consult._next_period_answer` |
| 10 | Three modes named Simple explanation, Explore my chart, Technical interpretation | Done | `web/app.js`, `modes.py`, yogas now have both extra modes |
| 11 | Essential PDF gains summary, key strengths, key challenges, important yogas | Done | `report._glance` |
| 12 | Comprehensive PDF gains the same summary, six part areas and full yoga readings | Done | `report.py` |
| 13 | No repeated "not verified" lines under readings | Done | removed from yoga cards, principles list, Ask answers and PDFs |
| 14 | Calculations stay deterministic | Done | no calculation code was changed |
| 15 | Tested on several different charts | Done | 5 fixed invented charts and 140 random ones |
| 16 | Interpretation written by an AI model | Not built | see section 6 |
| 17 | Statements tied to verified classical passages | Not built | see section 6 |

## 2. The engine

`interpret.build(bundle, now)` returns one object and stores it on the chart bundle, so a second caller on the same day gets the same object.

| Key | Contents |
|---|---|
| `version` | Interpretation version, printed in both reports |
| `as_of` | The date the timing statements were worked out for |
| `fingerprint` | First 16 characters of the chart fingerprint |
| `overview` | "Your horoscope at a glance". Rising sign and its ruler, Moon sign and star, best supported areas, most demanding areas, leading yoga, running period |
| `areas` | 15 life areas, each with `represents`, `interpretation`, `strengths`, `challenges`, `everyday`, `timing`, `overall`, plus the reasoning and provenance kept from 0.9.0 |
| `yogas` | `established`, `partial`, `not_evaluated`, `not_established`, `synthesis`, `note` |

Nothing in the engine calculates astronomy. It reads the verified chart, the audited yoga list and the weighing model added in 0.9.0, and writes sentences from fixed tables.

## 3. Yoga readings

Each established yoga carries these parts.

1. **Traditional meaning.** The same text for every chart.
2. **What this means in your chart.** Which houses each forming planet rules for this rising sign, where each sits, how they are linked, and whether each is a helpful planet for this rising sign. Each kind of yoga has its own logic. Raja and Dhana yogas name the houses joined. Viparita names the form (Harsha, Sarala or Vimala). The five Mahapurusha yogas name the house the planet colours.
3. **How it may show up in life.** Built from the houses the planets occupy and the manner of the best placed planet.
4. **What strengthens it** and **what limits it.** Each factor says what it changes. Combustion is explained as results that are less visible or credited elsewhere. A demanding house is explained as results that come through or after a testing stretch. Debilitation says plainly that cancellation is not settled here.
5. **When it may become relevant.** The running Mahadasha and Antardasha, the next Mahadasha of a forming planet, and the next Antardasha within ten years.
6. **In your chart, overall.** A strength tier and a place in the chart's order of importance.

Strength tiers depend on the condition of the forming planets and never on the name of the yoga.

| Tier | Shown as | Rule |
|---|---|---|
| well supported | Well supported | no forming planet is weak or qualified, at least one is firm, nothing noted against it |
| qualified | Established, with qualifications | formed, with at least one qualification |
| weakened | Established, but weakened | a forming planet is weak, or all are qualified |

Measured on 65 charts, all three tiers occur. No yoga with a combust, debilitated or badly housed planet is ever shown as well supported. Test INT 004 holds this.

The synthesis names every planet that takes part in more than one yoga and states that this is one planet's influence seen several ways. Each affected yoga repeats that in its own conclusion. It also names any house where several yogas concentrate.

## 4. Life Areas

Each of the 15 areas now reads in this order.

1. What this area represents
2. Personal interpretation
3. Strengths and opportunities
4. Challenges and their significance
5. How this may show up in everyday life
6. Timing and life phases
7. Overall assessment

Area specific content added.

| Area | Added |
|---|---|
| Career | nature of work from the 10th lord, and how the work tends to develop from the house it occupies |
| Wealth | savings (2nd), income (11th) and outgoings (12th lord and its house) read apart |
| Marriage | partner described from the 7th sign and planets in the 7th, then the 7th lord in the Navamsa |
| Parents | mother (4th, Moon) and father (9th, Sun) read apart |
| Education | Mercury's house and sign |
| Children | Jupiter's house |
| Health | rising sign and the manner of its ruler |
| Foreign, Spirituality, Courage | Rahu, Ketu and Mars by house |
| Home, Friends, Fortune, Love, Obstacles | where the ruling planet takes the matter |

The label of each area still comes from the weighing model of 0.9.0. No label changed in this release.

## 5. What each feature now shows

| Feature | Before | Now |
|---|---|---|
| Overview tab | identity, chart, periods, area grid | adds "Your horoscope at a glance" under the identity card |
| Life Areas tab | three parts | seven headings as above |
| Yoga card | rule, conditions, a source line on every yoga | six part reading, synthesis on top, rule one level down, leading yoga open |
| Ask, life area | three blocks | same seven headings, same sentences as the tab |
| Ask, yogas | rule audit and a table | same readings as the card, with Simple and Technical modes |
| Ask, full reading | area list | overview synthesis first, yoga synthesis last |
| Ask, "next period" | not understood | next Antardasha, read for the subject under discussion |
| Essential PDF | 4 to 5 pages | 5 pages on the three review charts. New page 2 with summary, key strengths, key challenges, important yogas |
| Comprehensive PDF | 27 to 29 pages | 35 to 36 pages. Summary page, six part areas, full yoga readings |

## 6. Two requirements that could not be met as written

1. **AI written interpretation.** The product has no language model. Every sentence comes from fixed rules and word tables. This keeps the privacy promise (no birth data leaves the server) and makes the same chart always read the same way. The cost is range. The wording is built from a finite set of sentence forms, so two people with similar placements will see similar sentences. Adding a model would mean sending chart data to an outside provider, which the owner has ruled out.
2. **Readings tied to classical sources.** 0 of 22 rules are verified against a named edition. The repeated warning lines were removed from individual readings as asked. The position is stated once on the Methodology page and once in each report under Method and limits. No verse or citation is invented anywhere. Provenance for every statement is still recorded in the data (`provenance`, `rules`) and is not printed under readings.

## 7. Limits of this release

1. The yoga library is small. It tests the combinations listed on the yoga card and no others.
2. Neecha Bhanga is still not evaluated. A debilitated planet in a yoga is described as needing time, with a note that cancellation is not settled.
3. Timing uses Vimshottari periods only. Transits are not used to time a yoga or an area.
4. Divisional chart evidence in yoga readings is limited to the Navamsa strength of the forming planets.
5. "How it may show up in life" is illustrative. It is composed from house and planet tables and has not been reviewed by a practising astrologer.
6. Rahu and Ketu take part in area readings but no yoga in the library is formed by them.

## 8. Files changed

| File | Change |
|---|---|
| `backend/jyotisha/interpret.py` | new, the engine |
| `backend/jyotisha/synthesis.py` | `read()` returns its parts separately |
| `backend/jyotisha/consult.py` | area, yoga, overview answers read the engine. New next period answer. `AREA_PARTS`, `YOGA_PARTS` |
| `backend/jyotisha/modes.py` | yoga modes, new mode labels, area simple mode uses the engine's assessment |
| `backend/jyotisha/api.py` | `/v1/chart` returns `interpretation`. `/v1/area` returns the seven blocks |
| `backend/jyotisha/report.py` | `_glance`, rebuilt `_yoga_section`, six part areas |
| `backend/jyotisha/web/app.js`, `styles.css` | overview card, yoga card, area parts, mode labels |
| `backend/jyotisha/taxonomy.py` | interpretation rules 5, PDF template 6 |
| `backend/tests/test_interpret.py` | new, INT 001 to INT 013 |
| `backend/tests/test_regression_browser.py` | INT 014 and updates to existing tests |

## 9. Privacy

No real birth data is in the repository. All tests use invented births. The tracked files were scanned for personal details before the commit.
