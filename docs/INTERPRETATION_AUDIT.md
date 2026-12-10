# Interpretation audit, version 0.7.0

## Structure of each of the 16 life areas

| # | Requirement | Where it comes from |
|---|---|---|
| 1 | What the area represents in everyday life | `guide.AREA_GUIDE`, one distinct sentence for each area |
| 2 | Which houses are considered | Area definition in `consult.AREAS` |
| 3 | Why those houses matter | `guide.AREA_GUIDE` |
| 4 | Planets and house lords in this chart | Calculated. Sign of each house, its lord, the lord's house, occupants |
| 5 | What supports it | Rule engine factors with the chart fact and its meaning |
| 6 | What strains or modifies it | Same |
| 7 | Divisional chart evidence | The area's own Varga, with the lord's sign and dignity there |
| 8 | Relevant Dasha periods | Periods whose lords rule or occupy the area's houses, with the reason stated |
| 9 | A practical example | Built from the first house lord's placement, labelled as an illustration |
| 10 | What cannot be concluded | Fixed limits for each area |

## Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| I 01 | Medium | Love and relationships shares the 5th house with Children, so their supporting factors overlap | Open. The introduction, the practical example and the significator differ. The factor lines about the 5th lord are the same because the chart fact is the same |
| I 02 | Medium | An area rated Unclear has no synthesis block | By design. The engine found too little to weigh |
| I 03 | Medium | Ratings rest on a count of factors, with no weighting by strength | Open |
| I 04 | Low | House phrases such as "your own self and health" repeat across areas that involve the 1st house | Open |
| I 05 | High | No practicing astrologer has reviewed any reading | Open |

## Safeguards kept

No prediction of death or length of life. Health and wealth readings carry a notice. No remedy, gemstone or matching advice. Every reading ends with what the chart cannot tell.

## Evidence

AREA 001 to 003, PLN 003, E2E 008, and the verifier in `test_consult.py` that checks statements against chart data over random charts.
