# Life area indication badges

Version 0.8.5.

## 1. Cause

The badge had `white-space: nowrap` and no maximum width. "Notable challenges or qualifications" is 36 characters, wider than a card in a four column grid, so it ran past the card edge into the next card.

## 2. Change

| Engine classification, unchanged | Badge before | Badge now |
|---|---|---|
| Strong traditional support | Strong supporting indications | Strong Support |
| Moderate traditional support | Supporting indications | Supportive |
| Mixed indications | Mixed indications | Mixed |
| Limited traditional support | Notable challenges or qualifications | Challenges |
| Insufficient evidence | Insufficient evidence for a firm assessment | Insufficient Evidence |

The fifth row was not in the request. It had the same overflow, at 43 characters, so it was shortened in the same style.

| Item | Detail |
|---|---|
| Where the wording changes | On screen badges only, through one table in `web/app.js`. Life Areas cards, the opened area and Ask Jyotisha answers use the same badge |
| What does not change | The engine's classifications, counts, evidence and readings. The API still returns the full wording. PDFs still print the full wording |
| Full wording | Kept as the badge tooltip and as its screen reader label |
| Colours | Unchanged. Jade for the two supporting levels, stone for Mixed, plain for Challenges |
| Size | One font size, weight, padding and a fixed height of 1.5rem for every badge in a card, including "Active now" |
| Fit | Badges are limited to the card width. One line by default. Wrapping is allowed only below 360 px |
| Timing card | Its label "Timing overview" is not a rating and is unchanged |

Files changed. `backend/jyotisha/web/app.js`, `backend/jyotisha/web/styles.css`, `backend/tests/test_regression_browser.py`.

## 3. Tests

Chrome through Playwright, two invented births that between them show all four levels.

| Check | Widths | Result |
|---|---|---|
| Every badge inside its card with at least 4 px at each side | 320, 360, 390, 430, 768, 820, 1024, 1280 px | Pass, 16 runs |
| No badge clipped | Same | Pass |
| One font, weight, padding and height across all badges | Same | Pass |
| No card overlaps another | Same | Pass |
| Cards in one row share one height | Same | Pass |
| No sideways scrolling, no console errors | Same | Pass |
| Classification on each card equals the engine's answer | 320 px | Pass |
| Longest title with the longest badge, "Insufficient Evidence" | 320 px | Pass |

Not tested. Safari, Firefox and physical phones.
