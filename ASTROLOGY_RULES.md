# Astrology Rules

Governing document for the rule library. Rules may be merged as `unverified` and used for readings without citation. A rule may be shown with a classical citation only after it meets every item in section 3.

## 1. Rule count

| Kind | Count | Status |
|---|---|---|
| Named rules (12 yogas, 1 strength rule, 2 Lagna lord rules) | 15 | In `rules.py`. All `unverified` |
| Generic judging principles (lord placement, dignity, occupants, aspects, significators, divisional confirmation) | 12 | In `consult.py`. All `unverified` |
| Structural tables used by the calculation engine | 3 | In code, source records pending |
| Rules with a verified chapter and verse record | 0 | Needs a source reviewer |

Every rule in the product is marked `unverified`. The conditions are the commonly taught Parashari ones, but nobody has checked a verse in an identified edition. So the product never shows a classical citation, and an automated test fails if a rule text mentions a chapter, verse or text name.

## 2. Rules in the library

| Rule | Required condition |
|---|---|
| Gajakesari | Jupiter in a kendra from the Moon |
| Budhaditya | Sun and Mercury in the same sign |
| Chandra Mangala | Moon and Mars in the same sign |
| Ruchaka, Bhadra, Hamsa, Malavya, Shasha | Mars, Mercury, Jupiter, Venus or Saturn in own or exaltation sign and in a kendra from the Lagna. Both parts are required |
| Raja Yoga | A kendra lord and a trikona lord joined by conjunction, mutual aspect or exchange, or one planet ruling a kendra and a trikona |
| Dhana Yoga | Lords of the 2nd, 5th, 9th and 11th joined by conjunction, mutual aspect or exchange |
| Viparita Raja Yoga | Lord of the 6th, 8th or 12th placed in the 6th, 8th or 12th |
| Parivartana | Two planets in each other's signs. Classed Maha, Dainya or Khala by the houses involved |
| Vargottama | Same sign in D1 and D9 |
| Lagna lord strong or strained | Lagna lord in a kendra or trikona with adequate dignity, or in a dusthana or debilitated |

Deliberately left out because their conditions are contested between sources. Kemadruma, Kala Sarpa, Neecha Bhanga, Mangal Dosha, gemstones, remedies and chart matching. The consultation engine declines these by name.

## 2.1 Weakening factors

From version 0.5.0 a yoga's chart evidence also states conditions that tradition reads as reducing it. A participating planet that is debilitated, combust, placed in house 6, 8 or 12, or that also rules one of those houses. For Viparita Raja Yoga, the case where the planet is also the Lagna lord. These never cancel or hide a yoga. They are shown beside it so the reader sees both. Cancellation rules and strength grading are not implemented. Like the rules themselves, these notes are commonly taught and unverified.

The yoga answer shows a table with one row per yoga. The rule's conditions are in one column and the facts of the chart that meet them in the next.

## 2a. Structural tables

Sign lords, Nakshatra lords and the Vimshottari order are definitions of the system. They are universally used. Their verse records are also pending.

## 2b. Support categories

The category shown with a reading is a fixed function of two counts, the supporting factors S and the opposing factors O.

| Condition, checked in order | Category |
|---|---|
| S plus O under 3 | Insufficient evidence |
| S at least 4 and S at least twice O | Strong traditional support |
| S and O within 1 of each other and both at least 2 | Mixed indications |
| S greater than O | Moderate traditional support |
| S equal to O | Mixed indications |
| Otherwise | Limited traditional support |

This is a counting rule, not a weighting by importance. A practicing astrologer weighs factors by judgment, which this rule does not reproduce. It is a statement about agreement inside the tradition and never a probability.

## 2c. Everyday meaning tables

Readings lead with plain language. Three tables in `consult.py` supply it, and all three are `unverified` traditional generalisations, not sourced rules.

| Table | Size | Used for |
|---|---|---|
| `MEANING` | 16 themes by 4 ratings, 64 sentences | What a rating traditionally means in daily life |
| `GOOD_INFLUENCE`, `HARD_INFLUENCE`, `PUSH_INFLUENCE` | 4, 7 and 7 planets | What a planet's presence means for a theme in everyday terms, such as delay, friction or goodwill |
| `SIGN_TRAITS` and `PARTNER_BY_PLANET` | 12 signs and 9 planets | The kind of partner shown by the 7th house |
| `WORK_BY_PLANET` | 9 planets | The kind of work linked to the 10th house lord and occupants |

Two more fixed schemes feed the plain reading.

| Scheme | Rule |
|---|---|
| Helpful or challenging planet | By houses ruled. Rising sign lord and lords of the 5th and 9th are favourable. A planet ruling one of 4, 7, 10 and one of 5, 9 is most favourable. Lords of 6, 8, 12 are challenging, of 3 and 11 mildly challenging. A planet ruling both a fortune house and a difficulty house is mixed. Others are neutral. This is a simplified textbook scheme |
| Tone of a period | A score. Plus 1 for a favourable planet, minus 1 for a challenging one. Plus 1 for exalted, Moolatrikona or own sign, minus 1 for debilitated. Minus 1 if combust. At least 1 is supportive, at most minus 1 is demanding, otherwise mixed |

Timing answers list the Antardashas ruled by the lord, occupants and natural planet of the area, inside an age range. A window is called Stronger when the Mahadasha lord is also one of those planets. They are described as periods when tradition expects the subject to come forward, never as dates of events.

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
