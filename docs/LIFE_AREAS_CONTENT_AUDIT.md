# Life areas. Content audit and new structure

Version 0.9.0. Interpretation rules version 4. Report template version 5.

## 1. What was wrong

Audit of the 15 house based areas as they stood in version 0.8.7, on the invented test birth (January 15, 1990, 6.30 am, Bengaluru).

| # | Finding | Evidence |
|---|---|---|
| 1 | Ten separate parts per area | In simple words, A practical example, How does this appear in my chart, In your chart, What supports it, What strains it, Taken together, Houses for this area, Planets tied to this area, What the chart cannot tell you |
| 2 | Length | Parents & Family ran to 616 words in its visible blocks, before two tables |
| 3 | The same placement explained several times | The 4th lord appeared in In your chart, in What supports it, in the house table and in the planet table |
| 4 | Distant phrasing | "Tradition expects", "tradition would read" and similar. The word "tradition" appeared 158 times in the application code |
| 5 | The label came from a count | Supporting and opposing factors were counted with equal weight. A lord in a good house counted as one for, even when the same planet was combust or debilitated, which counted as one against |
| 6 | An occupied house was scored | A natural malefic in a house always counted against it, including a planet that was itself the significator of the area |
| 7 | Long disclaimers under every area | Three to five lines each |
| 8 | A generic illustration under every area | Kept the page long without adding chart facts |

## 2. New structure

| Level | Shown | Content |
|---|---|---|
| 1. Main reading, always visible | What this area represents | One plain sentence. No Sanskrit |
| | What your chart suggests | The house lord first, then influences on the house, then the natural significator, then one sentence on how they stand together |
| | What to take away | One or two sentences, different from the summary, worded as tendency |
| 2. Optional | Explore the traditional reasoning, one disclosure, closed by default | Up to six parts. Houses and their lords. Planetary placements and conditions. Supporting and qualifying influences. Divisional chart evidence. Dasha timing. Traditional rules and sources |

Rules the structure enforces, each with a test.

| Rule | Test |
|---|---|
| A part with nothing to say is not shown | `LIFE 001`, `AREA 001` |
| A fact appears in one part only | `LIFE 001` |
| No tables repeat the text | `AREA 001`, `E2E 008` |
| The main reading uses none of ten technical terms | `LIFE 001`, `PLN 003` |
| No sentence is reused across the 15 areas of a chart | `LIFE 002` |
| One general note for the whole page, not one per area | `E2E 008` |

The general note, used once on the Life Areas page and once in each report.

> These readings reflect traditional Jyotisha interpretations. They describe possible themes and periods of emphasis, not certain outcomes. Astrology is not scientifically established as a predictive method.

## 3. Before and after, Parents & Family

Before, version 0.8.7. 616 words. Label Supporting indications.

> Overall, tradition would read this chart as fairly favourable for parents & family, with a few things to work through. The clearest support. The 4th lord Jupiter sits in the 7th house, an angular house. The main strain. Natural malefic Moon occupies the 9th house.
>
> What supports it. The 4th lord Jupiter sits in the 7th house, an angular house. This ties home and mother to marriage and partnership and puts its lord in one of the strong houses of the chart. The significator Moon sits in the 9th house, a trinal house.
>
> What strains it. Natural malefic Moon occupies the 9th house. Tradition reads this as changing moods and unsettled feelings in matters of luck, father and guidance.
>
> Taken together. 2 factors in this chart support parents & family and 1 strains it. By the counting rule used here, that reads as supporting indications.

The Moon was counted once for the area and once against it.

After, version 0.9.0. 227 words. Label Supporting indications.

> **What this area represents.** Your relationship with your parents, family connections, home environment and the support you receive from family.
>
> **What your chart suggests.** The Sun, the planet governing your 9th house of luck, father and guidance, is placed in the 2nd house, the area of family and savings. The Sun is in Makara, an unfriendly sign, which adds some friction. On balance this is a middling position, so the other factors carry more of the reading. In this area it is read for your bond with your parents and family.
>
> Jupiter, the planet governing your 4th house of home and mother, is placed in the 7th house, the area of marriage and partnership. That is one of the supportive positions in a chart. Jupiter is in Mithuna, an unfriendly sign, which adds some friction. On balance this is a middling position, so the other factors carry more of the reading. It is read here as a second voice on parents and family.
>
> The Moon is read alongside for parents and family, as the natural significator of the mother, the mind and emotional comfort in every chart. In yours it is in the 9th house, the very house of this area, well placed and in good condition.
>
> Taken together, for parents and family the support carries more weight than the qualifications.
>
> **What to take away.** Your family is supportive on the whole, with some distance or differences at times.

## 4. Where the structure is used

| Place | Use |
|---|---|
| Life Areas tab | Full three part reading and the reasoning disclosure |
| Overview | Area cards with the short label. Unchanged |
| Ask Jyotisha, a question about an area | The same three parts, then the same reasoning disclosure. A question about timing or the kind of partner or work is answered first |
| Essential report | One row per area. Label and takeaway |
| Comprehensive report | Three parts per area, then the reasoning in smaller type. Shared principles printed once after the areas |
| One page Kundali | No life area text, as before |

## 5. Removed

In simple words. A practical example. How does this appear in my chart. What supports it and What strains it as separate lists. Houses for this area and Planets tied to this area tables. What the chart cannot tell you under every area. The three follow up buttons under each area, replaced by one, Ask Jyotisha about this area.

## 6. Not changed

Planetary positions, houses, dignities, aspects, Dasha dates, divisional charts and yoga detection. No astronomy or chart calculation was touched. No calculation issue was found during this work.
