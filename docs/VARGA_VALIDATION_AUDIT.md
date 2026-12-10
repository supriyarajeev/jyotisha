# Varga validation audit, version 0.8.0

## What is implemented

D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D30 and D60. Thirteen charts. This is a selected subset of the classical sixteen. D27, D40 and D45 are not implemented and are not shown. The Comprehensive report now says this in its own words.

| Chart | Why it is included | Rule applied |
|---|---|---|
| D1 Rashi | The foundation | The sign itself |
| D2 Hora | Wealth | Sun's and Moon's halves by odd and even sign |
| D3 Drekkana | Siblings, effort | Sign, 5th and 9th from it |
| D4 Chaturthamsa | Property | Sign, 4th, 7th, 10th from it |
| D7 Saptamsa | Children | From the sign in odd signs, the 7th in even |
| D9 Navamsa | Marriage, strength of planets | From the sign in movable, 9th in fixed, 5th in dual |
| D10 Dasamsa | Career | From the sign in odd, 9th in even |
| D12 Dvadasamsa | Parents | From the sign |
| D16 Shodasamsa | Comforts, vehicles | From Mesha, Simha, Dhanu by quality |
| D20 Vimshamsa | Spiritual practice | From Mesha, Dhanu, Simha by quality |
| D24 Chaturvimshamsa | Education | From Simha in odd, Karka in even |
| D30 Trimsamsa | Difficulties | Five unequal parts ruled by Mars, Saturn, Jupiter, Mercury, Venus |
| D60 Shashtiamsa | Fine confirmation | From the sign, half degree parts |

## Validation that was actually run

| Check | Reference | Where |
|---|---|---|
| Hand worked cases for every chart | Worked by hand from the rules above | `tests/test_vargas.py` |
| Every part boundary, just before and at | Exact fractions | `tests/test_vargas.py` |
| Comparison with an independent implementation | PyJHora, an open source Jyotisha library | `tests/test_reference_pyjhora.py` |
| Exact distance from any point to its next change of sign in each chart | Checked against the rule at 668 points for each chart | VAR 002 |
| Each chart in the PDF equals the engine | All 130 cells of the summary table | PDF 002 |

The claim in the report now names PyJHora. PyJHora is one library with its own choices. Agreement with it shows two implementations agree, which is weaker than agreement with a published table.

## Alternative conventions

Other schools calculate some divisions differently. Known examples are the Hora, where a Parivritti method is also used, the Drekkana, which has several variants, and the Trimsamsa. This application uses the one rule stated for each chart and does not switch.

## Birth time

For every chart the reports give the exact arc from the Lagna to the nearest boundary where its sign in that chart changes, and an approximate clock time at one degree every four minutes. Charts from D16 upward carry a caution, and D60 a stronger one. An entered birth time is taken as given. The application does not know whether it comes from a birth record.

## Use in readings

D1 is the base. An area's reading names one divisional chart and reports the house lord's sign and dignity there as one factor among others.
