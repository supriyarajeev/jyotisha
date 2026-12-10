# PDF content quality audit, version 0.8.0

## Purpose of each report

| Report | Purpose | Interpretation |
|---|---|---|
| Traditional Janma Kundali, 1 page | Chart reference to print or hand to an astrologer | None |
| Essential Janma Patrika, 3 pages from version 0.8.2, with the current planetary periods section | Beginner's reference. Identity in simple words, D1 and D9, positions, all Mahadashas, current Antardashas, the three period levels named | None beyond plain definitions |
| Comprehensive Janma Patrika, 21 pages | Full interpretation. Contents, identity, charts, positions, Dasha, 13 divisional charts with time limits, 16 life areas, yoga analysis, method, glossary | All of it |

## Fixed against the baseline

| Baseline problem | Status |
|---|---|
| First Mahadasha row a day late | Fixed in all three |
| "Current Dasha" | Replaced by three named rows |
| Old area names, order and rating words | Replaced from the canonical list |
| Repeated explanations | Each explained once, then referenced |
| Template examples | Fifteen distinct illustrations |
| Timing without reasons | Reason on every line |
| "Fully established" | Removed. Four explicit statuses |
| Dhana and Viparita presentation | Corrected. See `YOGA_RULE_VALIDATION_AUDIT.md` |
| Unsupported validation wording | Names PyJHora and the selected subset |
| Split glossary term | Column widened |
| Versions | Engine, life areas, rules and template versions printed in the method note |

## Not changed

The Kundali does not carry a D9 chart. There is no room at a readable size on one page. D9 is in the Essential report and as a single chart download.

## One source

All three are built from one bundle by one request path, after `verify_export`.
