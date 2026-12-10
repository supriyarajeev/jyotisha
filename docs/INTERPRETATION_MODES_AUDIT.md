# Simple and technical views of one answer. Audit

Version 0.8.6.

## 1. Cause

There is no language model, prompt or response cache in this application. Ask Jyotisha is a set of fixed rules in `backend/jyotisha/consult.py`. The checks asked for gave these results.

| Check | Finding |
|---|---|
| Do both buttons call the same endpoint | Yes, `POST /v1/ask` |
| Is the mode parameter missing or ignored | **Both.** The page always sent `depth: "detailed"`. The mode travelled only as the words of the question, "Explain this simply" or "Give me the technical interpretation", which the router matched with a pattern. For a planet the router then called `_planet_answer(bundle, name, depth, now)`, and that function accepted `depth` and never read it |
| Are the templates identical | For planets, one template served every depth. Measured on the invented test chart, the Rahu answer was 3,210 characters in one mode and 3,227 in the other, differing only in the echoed question |
| For life areas | `depth` added three technical sections, but those sat in a part of the answer the page does not show when a plain answer exists. The visible blocks were the same |
| For other answers (Dasha, yogas, overview, houses) | The simple button fell through to "I could not match that question". The technical button returned "Which reading do you mean?" |
| Cache reuse across modes | No cache exists on the server or in the page |
| Was the page showing the original response again | No. It showed the new response, which happened to be the same text |
| How the buttons behaved | Each press added a new question and a new answer to the conversation |

## 2. What was built

| Part | Change | File |
|---|---|---|
| Mode as an explicit instruction | `/v1/ask` accepts `mode` of `simple` or `technical` with `context_topic`. The wording of the question no longer decides the mode | `api.py` |
| Two writers | A new module produces each view from the same bundle of chart facts. Nothing is recalculated and no classification changes | `modes.py` |
| Honest scope | Each answer says which views it has. Planets, the 16 life areas and the Dasha answer have both. Other answers have one, and show no switch rather than padded text | `api.py`, `modes.py` |
| Version | Every mode answer carries `mode` and `mode_version`. The page keeps fetched views under their own mode name for that one answer, so they cannot cross | `modes.py`, `web/app.js` |
| Page | The two buttons became a three way switch inside the answer card. Main answer, Explain simply, Explore technical details. The active one is filled and marked `aria-pressed`. A view replaces the content of the card. It is not added as a new question. Loading reads "Preparing". A failure shows a message and leaves the main answer in place | `web/app.js`, `styles.css` |

### Simple view, for a planet

1. What this placement means.
2. How it appears in your chart.
3. Why it may matter in everyday life.
4. When it becomes particularly relevant.
5. Important qualifications.

Everyday words only. Sign names are given with their English names. House, combustion, retrograde, Dasha, Mahadasha and Antardasha are explained where they first appear.

### Technical view, for a planet

1. Placement and chart context. Degree, house from the Lagna, retrogression, combustion with separation and orb, natural and functional nature.
2. House and house lord analysis. The house occupied and its class, its lord's placement, each house ruled with its occupants and aspects.
3. Sign, dispositor and dignity. With the dignity convention applied.
4. Nakshatra and its lord.
5. Conjunctions and applicable aspects. With separations, sign exchanges and the aspect convention.
6. Relevant divisional chart evidence. Navamsa always. Another divisional chart only when the planet rules or occupies the house that chart is read for.
7. Dasha activation and timing. All three running levels, and indirect activation through a dispositor, Nakshatra lord or conjunct period lord.
8. Supporting and conflicting factors. Each with the principle that makes it count.
9. Technical synthesis and limitations. Yogas only as audited condition by condition, differences between schools, and a plain statement that no classical verse is quoted because none has been verified.

Each section is labelled Chart fact, Traditional reading or Limits. Section 8 is left out when the chart gives nothing for it.

## 3. Test results

Three invented births, Bengaluru 1990, Chennai 1975 and New York 1985. Full suite at version 0.8.7 is 1,070 passed, 0 failed, 1 skipped.

| Check | Test | Result |
|---|---|---|
| All 9 planets, 3 charts. No sentence appears in both views | `MODE 001`, 27 runs | Pass |
| Simple view contains none of 14 technical terms | `MODE 001` | Pass |
| Technical view is at least 1.5 times longer and uses at least 3 such terms | `MODE 001` | Pass |
| Both views name the same sign and house | `MODE 001` | Pass |
| Technical view carries degree, Nakshatra, dispositor and Navamsa sign | `MODE 001` | Pass |
| Conjunctions, aspects, combustion and retrogression appear only where the chart has them | `MODE 002`, 3 charts | Pass |
| Every yoga named matches the audit status for that chart | `MODE 002` | Pass |
| No classical work or verse is cited | `MODE 002` | Pass |
| Life areas. Views differ and carry the same classification | `MODE 003`, 12 runs | Pass |
| Dasha. Views differ | `MODE 004` | Pass |
| Mode is taken from the parameter even when the question's words say the opposite | `MODE 005` | Pass |
| Same mode asked twice gives the same view | `MODE 005` | Pass |
| Answers with one view show no switch | `MODE 005`, `MODE 007` | Pass |
| In the browser. Three different views, active one marked, nothing added to the conversation, switching back uses what was fetched, main answer preserved | `MODE 006`, Rahu, Saturn and career, desktop and 390 px | Pass |
| Failed request leaves the main answer and recovers on the next press | `MODE 007` | Pass |

## 4. Limits

| Limit | Detail |
|---|---|
| Views exist for planets, life areas and Dasha only | Yogas, houses, the overview, the Navamsa comparison, the Nakshatra answer and the outlook keep one answer |
| The supporting and conflicting lists are not weighted | Stated in the view itself |
| Life area views reuse the existing area engine | The rebuild of all 16 areas is a separate, larger task now in the queue |
| Typed questions such as "explain this simply" still go through the older router | The switch is the reliable route |
