# Life area status labels. Overall indication and current period influence

Version 0.12.2. Interpretation version 8.

## 1. What "Active now" was

The badge was set in `consult.area_reading`. An area was marked active when any one of three running period lords (Mahadasha, Antardasha or Pratyantardasha) appeared in the area's list of relevant planets. That list held every planet that

1. rules any house read for the area,
2. sits in any of those houses,
3. is a natural significator of the area.

There was no weighting. A sub sub period of a few weeks counted the same as a major period of many years, and a planet that was only the general significator of a subject counted the same as the ruler of its house. The sixteenth card, the timing overview, was always marked active.

Measured on 60 random charts, the badge appeared on 12.6 of 16 cards on average. The lowest was 7 and the highest 16. So the brief's diagnosis is right. The rule marked an area active on any association at all.

## 2. The new rule

One function decides it for every feature, `consult.current_influence`.

| Link | Sub period lord (Antardasha) | Major period lord (Mahadasha) |
|---|---|---|
| Rules or sits in the area's own house, the first one listed for it | 3 | 2 |
| Rules or sits in another house read for the area | 1.5 | 1 |

| Total | Label |
|---|---|
| 3 or more | Prominent now |
| 1.5 to under 3 | Some influence now |
| under 1.5 | Not especially emphasized now |

What does not count on its own. Being the natural significator of the area. Aspecting the area's house. The sub sub period, which lasts weeks. For anyone under 18, marriage, children and money are never marked as current.

The sub period weighs more than the major period because it is the nearer influence. The major period is the background of many years.

## 3. Result

Measured on 305 charts, out of 15 areas.

| | Before | After |
|---|---|---|
| Areas marked on average | 12.6 of 16 "Active now" | 3.1 "Prominent now", 2.9 "Some influence now" |
| Areas with no timing label on average | 3.4 | 9.0 |
| Charts with every area marked | 2 of 60 | 0 of 305 |
| Fewest unmarked areas in any chart | 0 | 4 |

No number of marked areas is forced. In 17 of 305 charts fewer than 6 areas are unmarked, because the two period lords between them rule and occupy many houses. In 1 of 120 charts no area is prominent.

On the review chart (invented, January 15, 1990, Bengaluru) one card is marked. Wealth, Income & Financial Stability is Prominent now. The other 15 carry no timing label.

## 4. What the reader sees

1. Each card keeps its overall indication (Supportive, Mixed and so on). That label comes from the whole birth chart and is not affected by timing.
2. A second label appears only where the rule above finds a direct link. A filled pill for "Prominent now", an outlined pill for "Some influence now". A card with no second label is not especially emphasized now. The third label is not printed on every card, to keep the grid uncluttered.
3. Above the grid, on the Life Areas page and on the Overview. "Overall indication reflects your complete birth chart. Current period influence shows which areas are receiving greater attention from your ongoing planetary periods. An area with no second label is not especially emphasized now."
4. Inside each area, the Timing part opens with the same conclusion and the reason in ordinary words, for example "This area is prominent in your life now. The planet that rules both your current major period and its sub period sits in this part of your chart. That holds until September 14, 2028."

## 5. Same conclusion everywhere

| Place | Source |
|---|---|
| Life Areas cards and Overview cards | `areas_summary`, field `now` |
| Timing part of each area, website and Comprehensive report | `interpret` area, field `now` |
| Ask Jyotisha, area answers and the full reading | the same Timing lines |
| Ask Jyotisha, timing answer, "Areas given traditional emphasis now" | only areas at Prominent or Some, with their level |
| Dasha page and both reports, "What to pay attention to" | up to three Prominent areas, strongest first |
| Comprehensive report, "Life themes given emphasis" | Prominent areas only |

The old sentence in the technical reasoning, which said the period "is active" for an area on any link, now says that a link through a significator alone is secondary.

## 6. Tests

| ID | What it proves |
|---|---|
| NOW 001 | On 125 charts the level of every area is recomputed independently from the table above and matches. An area with no house link is never marked. The reason is in ordinary words with a date and no planet name. At least 3 areas are unmarked in every chart and 8 or more on average. The count differs between charts |
| NOW 002 | On 3 charts the cards, the area detail, Ask Jyotisha and the Comprehensive report state the same timing conclusion. The overall label does not change with timing. A 13 year old is never shown marriage, children or money as current |
| NOW 003 | In the browser at desktop and 390 px. The explanation is shown above both grids. "Active now" no longer appears. Each card's second label matches the engine. Opening a prominent area and an unmarked area shows the matching Timing sentence |
| BADGE 001 | The longest timing label still fits inside the narrowest card |

## 7. Limits

1. The weights (3, 2, 1.5, 1) and the thresholds are my judgment of how the tradition ranks these links. They are not taken from a cited source.
2. Transits are not used. Only Vimshottari periods decide current influence.
3. Aspects from a period lord onto an area's house are ignored. Some astrologers would count them.
4. The overall labels were left as they are (Strong Support, Supportive, Mixed, Challenges, Insufficient Evidence). The brief offered other wording as a possibility. Say so if you want them renamed.
