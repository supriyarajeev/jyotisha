# Life areas. How the reading is reached, and review on three charts

Version 0.9.0. Code in `backend/jyotisha/synthesis.py`.

## 1. From counting to weighing

| | Before | Now |
|---|---|---|
| Method | Count factors for and against, each worth one | Weigh the main factors in a fixed order, by how they interact |
| A house lord well placed but combust or debilitated | One for, one against | One finding, "qualified". The position helps, the planet's condition holds it back |
| A strong planet in a demanding house | One for, one against | One finding, "qualified". Capable, by a longer road |
| An occupied or empty house | Occupants scored | Neither is good or bad in itself. Only the nature of an occupant or aspect is read |
| The area's own significator sitting in the area's house | Scored as a malefic occupant when a malefic | Read once, as the significator. Schools differ on this placement, so it is not scored against the house |
| Natural significator and house lord | Counted alike | Read in that order, and named as different things |
| A planet that is both lord and significator | Counted twice | Read once, as the lord |
| Cancellation such as Neecha Bhanga | Not applied | Not applied. The engine does not evaluate its conditions, and the reading says so |
| Numbers shown | Counts of factors | None |

## 2. The order of weight

1. **The lord of the area's house.** Placement (supportive, ordinary, demanding) and condition (strong, comfortable, average, uneasy, strained) are read together into one of four findings.

| Finding | Meaning |
|---|---|
| Firm | Sound condition in a supportive or ordinary house |
| Moderate | Nothing notably strong or weak |
| Qualified | Position and condition disagree |
| Weak | Strained and badly placed, or debilitated outside a supportive house |

2. **Influences on the house.** Helped (benefic occupant or aspect), pressured (malefic occupant, or the aspect of Saturn or Mars), both, or quiet. A malefic in the 3rd, 6th, 10th or 11th house is read as productive.
3. **The natural significator.** The same four findings, for the first two significators that are not already house lords.
4. **Confirmation only.** The lord's dignity in the relevant divisional chart, and any yoga the audit establishes for the area.

## 3. How the label follows

| House lord | Label |
|---|---|
| Firm | Strong Support only when the house is helped or quiet, the significator is firm or moderate, nothing tempers it and something backs it. Mixed when the house is pressured and the significator weak. Otherwise Supportive |
| Moderate | Supportive with backing and no pressure. Challenges only when the house is pressured, the significator weak and nothing backs it. Otherwise Mixed |
| Qualified | Supportive only when the house is helped and the significator sound. Challenges only when the house is pressured and the significator weak. Otherwise Mixed |
| Weak | Mixed when the house is helped or the significator firm. Otherwise Challenges when there is strain. Otherwise Mixed |

When the main factors disagree the label is Mixed. Over 60 random charts, 900 area readings, the labels fell as follows.

| Label | Before, by counting | Now, by weighing |
|---|---|---|
| Strong Support | 263 | 42 |
| Supportive | 139 | 317 |
| Mixed | 269 | 451 |
| Challenges | 171 | 90 |
| Insufficient Evidence | 58 | 0 |

The new method is more cautious at both ends. That is deliberate. A label of Strong Support or Challenges now needs the main factors to agree.

## 4. Labels on the three review charts

Invented births. A, January 15, 1990, 6.30 am, Bengaluru. B, June 15, 1975, noon, Chennai. C, March 2, 1985, 9.15 am, New York. S+ Strong Support, S Supportive, M Mixed, C Challenges. Before then after.

| Area | A | B | C |
|---|---|---|---|
| Self, Health & Vitality | M, M | S, S | C, **M** |
| Career, Profession & Purpose | S+, **S** | S, **M** | M, **C** |
| Wealth, Income & Financial Stability | M, M | M, M | M, **C** |
| Marriage & Partnership | M, **S** | M, **S** | C, **M** |
| Love & Relationships | C, **M** | C, C | C, **M** |
| Children & Progeny | S, **M** | M, M | C, **M** |
| Education, Knowledge & Intelligence | S+, **M** | C, **M** | M, M |
| Home, Property & Assets | M, M | M, M | M, **S** |
| Parents & Family | S, S | M, M | S, S |
| Siblings, Courage & Initiative | M, M | C, C | C, **M** |
| Friends, Networks & Social Gains | S, S | M, M | M, M |
| Fortune, Dharma & Opportunities | S, **M** | M, M | S, S |
| Challenges, Obstacles & Recovery | M, M | S+, **S** | M, M |
| Travel, Foreign Connections & Settlement | C, **M** | S+, **S** | S, **M** |
| Spirituality & Inner Growth | M, M | S+, **M** | S, **M** |

23 of 45 labels changed. A user who saw the earlier version will see different labels on some areas. Example of why, chart A, Education. Before, Strong, because lord in a trine, a benefic aspect and a yoga each counted for it. Now, Mixed, because the 5th lord is found weak and the house is pressured, while the significator is firm. The main factors disagree.

## 5. Review of all 15 areas on three charts

Checked by test on every area of every chart, 45 readings (`LIFE 001`, `LIFE 002`, `LIFE 004`).

| Check | Result |
|---|---|
| Opening sentence names the true lord of the area's house and the house it occupies, against the calculation object | 45 of 45 |
| Combustion and debilitation stated only for planets that have them | 45 of 45 |
| Reasoning gives the lord's degree, sign and dignity as calculated | 45 of 45 |
| Main reading free of ten technical terms and of the banned phrasings | 45 of 45 |
| Takeaway differs from every sentence of the summary | 45 of 45 |
| No empty part, parts in the fixed order, no fact in two parts | 45 of 45 |
| No sentence shared between any two areas of a chart | 3 of 3 charts |
| Paired areas answer different questions. Marriage and Love, Children and Education, Wealth and Career, Parents and Home, Friends and Siblings, Fortune and Spirituality | 3 of 3 charts |
| Label, takeaway and opening identical on the website and in both reports | 3 of 3 charts |
| No yoga named beyond those the audit establishes | By construction. Only audited rules reach the reading |

Read by eye in full. Parents & Family, Marriage, Home, Wealth and Career on chart A, Career on chart B, Love on chart C, and the first two areas of the Comprehensive report.

Over 40 further random charts, 600 readings (`LIFE 003`). A weak or qualified lord never gives Strong Support. A firm lord never gives Challenges. All four labels occur.

## 6. Limits, stated plainly

| Limit | Effect |
|---|---|
| The weighing is a fixed rule written for this application | It reflects commonly taught Parashari priorities. It has not been reviewed by a practising astrologer, and no classical verse is cited |
| Neecha Bhanga and similar cancellations are not evaluated | A debilitated planet is read as weakened even where a classical cancellation might apply |
| Only the first two significators enter the summary | Others are listed in the reasoning |
| Functional benefic and malefic status of occupants is not weighed | Natural benefic and malefic nature is used for influences on a house |
| Sentences are assembled from fixed parts | They are specific to the chart, but a reader of several areas will notice the shared construction |
| Reading by eye covered 8 of 45 area readings in full | The rest were checked by test only |
