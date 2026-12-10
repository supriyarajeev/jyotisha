# Life area taxonomy, version 2

Defined once in `backend/jyotisha/taxonomy.py`. Everything else reads it.

| # | Id | Label | Engine key | Houses read | Supporting houses | Significators | Varga |
|---|---|---|---|---|---|---|---|
| 1 | `self_health_vitality` | Self, Health & Vitality | `health` | 1 | 6, 8 | Sun, Moon | D1 |
| 2 | `career_profession_purpose` | Career, Profession & Purpose | `career` | 10 | 6, 2, 11 | Sun, Saturn, Mercury, Jupiter | D10 |
| 3 | `wealth_income_stability` | Wealth, Income & Financial Stability | `wealth` | 2, 11 | 5, 9 | Jupiter, Venus | D2 |
| 4 | `marriage_partnership` | Marriage & Partnership | `marriage` | 7 | 2, 4 | Venus, Jupiter | D9 |
| 5 | `love_relationships` | Love & Relationships | `love` | 5 | 7, 11 | Venus | D9 |
| 6 | `children_progeny` | Children & Progeny | `children` | 5 | 9 | Jupiter | D7 |
| 7 | `education_knowledge` | Education, Knowledge & Intelligence | `education` | 4, 5, 9 | 2 | Mercury, Jupiter | D24 |
| 8 | `home_property_assets` | Home, Property & Assets | `home` | 4 | 2, 11 | Moon, Mars, Venus | D4 |
| 9 | `parents_family` | Parents & Family | `parents` | 9, 4 | | Sun, Moon | D12 |
| 10 | `siblings_courage` | Siblings, Courage & Initiative | `courage` | 3 | 11 | Mars | D3 |
| 11 | `friends_networks_gains` | Friends, Networks & Social Gains | `friends` | 11 | 3 | Jupiter | D1 |
| 12 | `fortune_dharma` | Fortune, Dharma & Opportunities | `fortune` | 9 | 5, 11 | Jupiter | D9 |
| 13 | `challenges_recovery` | Challenges, Obstacles & Recovery | `obstacles` | 6, 8, 12 | | Saturn | D30 |
| 14 | `foreign_travel_settlement` | Travel, Foreign Connections & Settlement | `foreign` | 12, 9 | 7, 4 | Rahu | D1 |
| 15 | `spirituality_inner_growth` | Spirituality & Inner Growth | `spirituality` | 9, 12 | 5 | Jupiter, Ketu | D20 |
| 16 | `life_phases_timing` | Life Phases, Turning Points & Timing | `timing` | None. Integrative | | | |

Definitions are the sentences given in the brief and are stored beside each label.

## Compatibility

Input accepts the canonical id, the engine key, and the older names `higher_education`, `advanced_studies` and `life_phases`. Output carries both `id` and `key`. `GET /v1/topics` returns the list, the taxonomy version and the aliases.

## Assessment labels

| Engine category | Label shown |
|---|---|
| Strong traditional support | Strong supporting indications |
| Moderate traditional support | Supporting indications |
| Mixed indications | Mixed indications |
| Limited traditional support | Notable challenges or qualifications |
| Insufficient evidence | Insufficient evidence for a firm assessment |

The brief listed four labels. A fifth, Supporting indications, is kept so that a modest margin is not shown as a strong one. Labels summarise a count of factors. They are not probabilities.

## Known limit

Love & Relationships and Children & Progeny both read the 5th house, as tradition does. Their significators, divisional charts, introductions and illustrations differ. Facts about the 5th lord are shared, and the full report now explains each such fact once.
