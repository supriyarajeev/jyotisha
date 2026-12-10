# Source and rule register

From version 0.9.2 the register is kept as data in `backend/jyotisha/sources.py`, with 22 entries, and is served at `/v1/sources`. This page is the earlier written form and is kept for its notes. See `REFERENCE_USAGE_AUDIT.md`.

## Written form, version 0.8.0

## Status of classical verification

No edition of Brihat Parashara Hora Shastra, Brihat Jataka, Phaladeepika, Saravali, Jataka Parijata or Uttara Kalamrita was consulted in building or auditing these rules. No chapter, verse, translation or quotation is therefore recorded, and none is shown anywhere in the product.

Every rule below is in class 2. A reviewer with the texts is needed to move any rule to class 1.

| Class | Meaning | Rules in this class |
|---|---|---|
| 1 | Verified against a named passage | 0 |
| 2 | Commonly taught Parashari rule, not yet verified against a passage | 15 |
| 3 | Modern interpretive convention | The assessment labels, the counting of factors |
| 4 | Synthesis specific to this application | The practical illustrations, the wording of plain explanations, the choice of houses for an area where traditions vary |

## Conventions

Parashari. Sidereal zodiac, Lahiri ayanamsha, mean node, whole sign houses, Vimshottari Dasha with a year of 365.25 days. No Jaimini, Nadi or KP technique is used.

## Rules in `rules.py`

| Rule ID | Rule as applied | Conditions | Not evaluated | Known differences between authorities |
|---|---|---|---|---|
| YOGA_GAJAKESARI | Jupiter in a kendra from the Moon | One | Strength of either planet beyond the listed reducing factors | Some ask that both be strong and unafflicted |
| YOGA_BUDHADITYA | Sun and Mercury in one sign | One | Distance between them | Many discount it when Mercury is combust. Shown as a reducing factor |
| YOGA_CHANDRA_MANGALA | Moon and Mars in one sign | One | | Some also accept mutual aspect |
| YOGA_RUCHAKA, BHADRA, HAMSA, MALAVYA, SHASHA | Planet in own, Moolatrikona or exaltation sign, in a kendra from the Lagna | Two | | Some also count kendras from the Moon. Reported, not accepted |
| YOGA_RAJA | A kendra lord and a trikona lord linked, or one planet ruling both | One | Relative strength | Definitions vary widely |
| YOGA_DHANA | Any two lords among the 2nd, 5th, 9th and 11th, of different houses of that set, linked | One | | The rule is a common simplification. Fuller statements add the Lagna lord and specific pairs |
| YOGA_VIPARITA_RAJA | Harsha, Sarala or Vimala. A lord of the 6th, 8th or 12th in one of those houses. One form suffices | One of three | Freedom from other influence | Stricter readings require the planet to be unconjoined and unaspected |
| YOGA_PARIVARTANA | Two planets in each other's signs | One | | Maha, Dainya and Khala types are distinguished |
| FACT_VARGOTTAMA | Same sign in D1 and D9 | One | | |
| LAGNA_LORD_STRONG, LAGNA_LORD_WEAK | Lagna lord's house and dignity | Two | | These are placement strengths, not named yogas |
| NEECHA_BHANGA | Not implemented | | All of it | Lists of cancelling conditions differ |

## Factors used in area readings

House lord's placement and dignity, occupants, aspects of Jupiter, Venus, Saturn and Mars on the house, the significator's placement and dignity, combustion, the lord's sign in the area's divisional chart, yogas established for the area, and Dasha lords tied to the area. Natural benefic or malefic nature and functional role for the Lagna are reported separately. All are class 2.

## Statement shown to users

Jyotisha is a traditional interpretive practice. Readings describe tendencies and periods of emphasis and are not scientifically established predictions.
