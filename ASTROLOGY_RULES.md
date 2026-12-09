# Astrology Rules

Governing document for the classical rule library. The library is empty of interpretive rules today. That is deliberate. No interpretive rule is merged until it meets section 3.

## 1. Rule count

| Kind | Count | Status |
|---|---|---|
| Interpretive rules (yogas, results of placements, Dasha results) | 0 | Phase 5 |
| Structural tables used by the calculation engine | 3 | In code, source records pending |

## 2. Structural tables in code

These are definitions of the coordinate system, not predictions. They are universally used in Parashari practice. Exact chapter and verse records have not yet been verified by a source reviewer, so none is cited here.

| Table | Location | Verification status |
|---|---|---|
| 12 Rashis and their lords | `zodiac.py` RASHIS | Source record pending |
| 27 Nakshatras and their Vimshottari lords | `zodiac.py` NAKSHATRAS | Source record pending |
| Nakshatra span 13 deg 20 min, Pada span 3 deg 20 min | `zodiac.py` | Arithmetic (360 / 27 and 360 / 108) |

## 3. Admission criteria for an interpretive rule

A rule is merged only when all 7 hold.

1. It has a machine checkable condition written in code, with required, optional and exclusion conditions.
2. It names its text, chapter and verse or passage identifier.
3. The passage has been read in an identified edition by a reviewer. The edition and translator are recorded.
4. Sanskrit, if stored, was copied from that edition and checked. Sanskrit is never generated.
5. Copyright status of the translation is recorded. Copyrighted translations are referenced and paraphrased, not reproduced.
6. It names its tradition (general Parashari, Karnataka, Tamil, Telugu, Kerala). Jaimini rules live in a separate module.
7. It has at least one positive and one negative test chart.

A rule that fails item 2, 3 or 4 may be stored only with `verification_status = unverified` and may never be shown as a classical citation.

## 4. Rule record

| Field | Notes |
|---|---|
| `rule_id` | Stable identifier |
| `kind` | yoga, placement, lordship, dasha, aspect, varga |
| `required_conditions`, `optional_conditions`, `exclusion_conditions` | Executable predicates over the calculation record |
| `result_text` | Paraphrase of the traditional result |
| `polarity` | supporting, opposing, neutral for each life area |
| `source_passage_id` | Link to the source library |
| `tradition` | See item 6 above |
| `verification_status` | verified, unverified, disputed |
| `reviewer`, `reviewed_on` | Who checked the source |
| `test_chart_ids` | Positive and negative cases |

## 5. Primary texts to ingest (none ingested yet)

Brihat Parashara Hora Shastra, Brihat Jataka, Phaladeepika, Saravali, Jataka Parijata, Uttara Kalamrita. Editions, translators and licensing must be chosen and recorded before ingestion. This choice needs a practitioner and a Sanskrit reviewer.

## 6. Conflicts

When two verified rules disagree, both are stored and both are shown. The engine does not pick a winner silently. Priority orderings, if any, are recorded here with the name of the reviewer who set them.

## 7. Prohibited

Invented verses, invented chapter numbers, modern blog material labeled as classical, a yoga declared with any required condition unmet, a single association turned into a prediction.
