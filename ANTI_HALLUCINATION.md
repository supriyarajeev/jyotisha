# Anti Hallucination Controls

Governing document. No feature may weaken a rule below. A pull request that relaxes one must say so in its title and update this file.

## 1. Core rule

No evidence, no statement. A sentence shown to a user is allowed only if each fact in it traces to a calculation record or to a verified source record.

## 2. The eight rules

| # | Rule | Enforcement point | Status |
|---|---|---|---|
| 1 | No evidence, no prediction. A position, yoga or classical attribution that the engine or rule library did not supply cannot appear | Rule engine supplies every fact. Verifier test | Enforced |
| 2 | All astronomy, Nakshatra, chart, Varga and Dasha values come from deterministic code. The LLM never computes them | Architecture. The LLM receives JSON and has no calculation tools | Enforced. No LLM exists in the code |
| 3 | Every interpretation references structured evidence objects | Every answer returns its evidence list with ids | Enforced |
| 4 | The system searches for contradicting indications and shows them | Every area answer has a contradictory factors section | Enforced |
| 5 | Every claimed classical rule points to a source record. No invented chapter or verse | All rules marked unverified. No citation is ever shown | Enforced by test |
| 6 | No numeric confidence. Only the five qualitative support categories | Fixed category function. Test rejects percentages | Enforced |
| 7 | Uncertainty is disclosed (birth time, time zone history, ayanamsha, tradition, conflicting rules, missing sources) | Engine warnings and a limitations list on every answer | Enforced |
| 8 | Never force an answer. Use the fixed insufficient evidence sentence | Fallback answer for unknown and unsupported topics | Enforced |

Fixed fallback sentence. "I do not have sufficient verified chart evidence or classical source support to make that conclusion."

## 3. What is enforced in code today

1. The engine fails loudly instead of degrading. Missing ephemeris files raise an error (tested).
2. Ambiguous and nonexistent local times raise errors instead of being guessed (tested).
3. A place name never resolves silently (tested).
4. Classification never uses rounded values (tested at every boundary).
5. Every record carries its conventions and a fingerprint (tested).
6. A reported mismatch never alters a chart. A recalculation creates a new record.
7. **No language model is used anywhere.** Ask My Astrologer is a deterministic rule engine. It routes a question by keywords, assembles evidence from calculated facts and writes the answer from templates. It cannot state a position, yoga or date that the engine did not compute. A test fails if any AI provider or network library appears in the backend.
8. **A verifier test checks the answers.** For 25 random charts, every area, every depth and 7 other question types, each statement of the form "planet is in sign in house" and each date is checked against the calculation record. Over 3000 statements are checked on every test run, with 0 mismatches allowed.
9. A yoga fires only when every required condition holds. Each has a negative test.
10. Unsupported topics are declined with the fixed sentence. Lucky numbers and colours, gemstones, remedies, mantras, chart matching and anything unrecognised.
11. Death and length of life are never predicted. Health answers carry a no diagnosis notice. Wealth answers carry a no financial advice notice. Questions asking for a guarantee get a notice that no chart guarantees an event.
12. Answers contain no percentages. Only the five support categories are used.

13. The interface shows plain English answers. The technical evidence list, the rule records and the factor counts are still returned by the API with every answer, so each statement stays traceable even though the screen keeps them out of the way.
14. Plain sentences are assembled from fixed tables keyed to calculated facts. The tables are listed in `ASTROLOGY_RULES.md` and are all marked unverified.

## 3a. What is still not true

1. No rule has a verified classical source. Every rule is labelled unverified and no citation is shown.
2. No practicing astrologer has reviewed a single reading.
3. The support category counts factors. It does not weigh them the way an expert would.
4. Keyword routing can misread a question. When it does, the answer is still built only from real chart facts, but it may answer a different question from the one meant.
5. The library covers 15 named rules. Many classical yogas are absent.

## 4. Design for an optional language model layer (not built)

0. This layer does not exist. If added, it must be opt in, because it would send chart data to an outside provider, and the user must be told before the first use.
1. The LLM receives the calculation record, the fired rules and the retrieved source passages. Nothing else.
2. The LLM returns structured output. Each claim carries the evidence ids and rule ids it relies on.
3. A deterministic verifier checks each claim. Planet, sign, house, Nakshatra, date and yoga names must match the record. Rule ids must be in the fired set. Citations must match a source record with status `verified`.
4. One failed claim rejects the whole answer. The system retries once, then returns the fallback sentence for that part.
5. Rejections are logged with the offending claim for review.

## 5. Support categories

Strong traditional support, moderate traditional support, limited traditional support, mixed indications, insufficient evidence. The mapping from fired rules to a category will be a documented deterministic function in `ASTROLOGY_RULES.md`. These describe interpretive support inside the tradition. They are not event probabilities, and astrological interpretation is not scientifically established fact.

## 6. High stakes limits

No medical diagnosis, no death prediction, no advice to stop treatment, no investment advice, no guaranteed events, no fear based framing, no statement that a negative event is inevitable.

## 7. Honesty about the product

The product never claims a degree, a title or years of practice. Depth comes from validated calculation, verified sources, expert review and visible reasoning.
