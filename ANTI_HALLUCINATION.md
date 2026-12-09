# Anti Hallucination Controls

Governing document. No feature may weaken a rule below. A pull request that relaxes one must say so in its title and update this file.

## 1. Core rule

No evidence, no statement. A sentence shown to a user is allowed only if each fact in it traces to a calculation record or to a verified source record.

## 2. The eight rules

| # | Rule | Enforcement point | Status |
|---|---|---|---|
| 1 | No evidence, no prediction. A position, yoga or classical attribution that the engine or rule library did not supply cannot appear | Output verifier (Phase 7) | Designed |
| 2 | All astronomy, Nakshatra, chart, Varga and Dasha values come from deterministic code. The LLM never computes them | Architecture. The LLM receives JSON and has no calculation tools | Enforced for Phase 2 (no LLM exists in the code path) |
| 3 | Every interpretation references structured evidence objects | Evidence schema (Phase 5) | Designed |
| 4 | The system searches for contradicting indications and shows them | Rule engine returns supporting and opposing rules together (Phase 6) | Designed |
| 5 | Every claimed classical rule points to a source record. No invented chapter or verse | Foreign key from rule to source passage, plus `verification_status` | Schema drafted |
| 6 | No numeric confidence. Only the five qualitative support categories | Output schema rejects percentages in interpretations (Phase 7) | Designed |
| 7 | Uncertainty is disclosed (birth time, time zone history, ayanamsha, tradition, conflicting rules, missing sources) | Engine warnings today. Interpretation layer later | Enforced for calculation warnings |
| 8 | Never force an answer. Use the fixed insufficient evidence sentence | Verifier fallback (Phase 7) | Designed |

Fixed fallback sentence. "I do not have sufficient verified chart evidence or classical source support to make that conclusion."

## 3. What is enforced in code today

1. The engine fails loudly instead of degrading. Missing ephemeris files raise an error (tested).
2. Ambiguous and nonexistent local times raise errors instead of being guessed (tested).
3. A place name never resolves silently. Search returns candidates with `requires_confirmation` set (tested).
4. Classification never uses rounded values (tested at every boundary).
5. Every record carries its conventions and a fingerprint (tested for reproducibility).
6. The user confirmation step is a checkpoint only. A reported mismatch never alters a chart. A recalculation creates a new record with a new fingerprint and the old one is kept.

## 4. Verifier design for the interpretation phases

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
