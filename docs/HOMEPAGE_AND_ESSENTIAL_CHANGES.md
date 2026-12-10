# Landing page and Essential report changes, version 0.8.2

## 1. Three free PDF reports section

| | Before, version 0.8.1 | After |
|---|---|---|
| Heading | Three free PDF reports. One complete birth chart. | Three free PDF reports |
| Supporting text | One sentence of 19 words | "Choose the level of detail you want. All three are included with your Janma Patrika." |
| Items | Numbered 01 to 03, each with a title, a description of about 20 words and a "Free PDF download" label | Traditional, One-page Kundali. Essential, Key chart details. Comprehensive, In-depth report. A small document mark beside each |
| Free indicator | Three labels | One small "Free" tag beside the closing line "Download, save and revisit anytime." |
| Words in the section | 96 | 33 |
| Height on desktop | About 330 pixels | Under 230 pixels |
| Space above | The heading sat against the feature grid | At least 36 pixels clear of it |
| Phone | Three tall blocks | Three short rows in one column |

The three names match the Downloads tab and the file names. No PDF content, generation code or download behaviour changed. Test HOME 002.

## 2. Wording for a wider audience

| Place | Before | After |
|---|---|---|
| Sample chart description | "See how birth details translate into a South Indian Rashi chart, with planetary placements, Lagna, Rashi, Nakshatra and Dasha." | "See how your birth details translate into a Vedic birth chart, with planetary positions, Lagna, Rashi, Nakshatra and Dasha." |
| Sample disclosure | "Illustrative birth details, calculated by the same engine used for your chart." | "Illustrative birth details, calculated using the same engine as your chart. Sample chart: 15 January 1990, 6:30 am, Bengaluru, an invented birth." with the dash as supplied |
| PDF section | "your South Indian birth chart" | Removed with the long descriptions |

The landing page no longer uses the regional name. The Methodology page keeps one technical reference. The chart is drawn "in the fixed sign layout, known as the South Indian format". "Parashari Jyotisha" is unchanged wherever it names the framework. The chart layout and the calculation engine are unchanged. Tests HOME 002, POS 001, E2E 001.

## 3. Essential Janma Patrika, "Your Current Planetary Periods"

New section on page 2. The report is now 3 pages.

| Part | Content | Source |
|---|---|---|
| Highlight | Mahadasha in a tinted box with the largest type. Antardasha and Pratyantardasha beside it. Exact start and end and time remaining for each. The date the report was generated | `bundle["running"]` from `dasha.py` |
| Reading | What the Mahadasha lord signifies, then its sign, house, rulership through its sign lord where it rules none, and conjunctions, from this chart. How the Antardasha lord modifies it and how the two lords relate. The Pratyantardasha lord's placement. Up to three life areas emphasised, each with its reason | `insight.period_profile`, the chart analysis, `taxonomy.py` |
| Upcoming | The next Antardasha and the next three Mahadashas, with exact dates and each lord's sign, dignity, house and rulership in this chart | `bundle["dasha"]` |
| Limits | "They describe emphasis. They do not say what will happen." | |

The full Mahadasha and Antardasha tables follow on page 3. The planetary table is not repeated.

No date is produced by text generation. The application has no language model.

### Tests

| Test | Result |
|---|---|
| ESS 001. Dates of all three levels equal the engine and appear identically in the Kundali and Comprehensive reports. Reading cites this chart. Upcoming rows correct | Pass |
| ESS 002. Report generated on four different dates, in 2010, 2022, 2030 and 2050, highlights Moon, Mars, Rahu with Jupiter, and Jupiter | Pass, 4 of 4 |
| ESS 003. One second before a boundary the old Antardasha is current. At the boundary instant the new one is. No gap or overlap at any level | Pass |
| ESS 004. A different birth gets different periods and a different reading | Pass |

### Limits

Dates are UTC dates, stated in the section. For a reader far from Greenwich a boundary can read one day off the local date. Aspects on the period lords are included when the period explanation reports them. The reading is a rule based summary and has not been reviewed by an astrologer.
