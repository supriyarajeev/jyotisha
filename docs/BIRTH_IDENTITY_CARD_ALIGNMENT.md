# Birth identity card alignment

Version 0.8.7. Layout only. Content, colours and type are unchanged.

## 1. Cause

Each of the five sections laid itself out alone, so a value that wrapped to two lines, or a label with a help icon, pushed that one section's lines down and out of step with its neighbours. Columns were sized by `auto-fit`, so they were not always equal, and the help icon could drop to a second line beside a long label.

## 2. Change

| Item | Before | Now |
|---|---|---|
| Columns | `auto-fit`, at least 150 px | Five equal columns on desktop |
| Rows | Each section independent | The five sections share three rows through CSS subgrid. Label, value and description each start on one line across the card |
| Label and help icon | Could wrap apart | One line, never wrapped. The icon is 22 px and sits beside the label |
| Long values | Shifted that section | Wrap inside their column. The description row moves down for all sections together |
| Dividers | Uneven heights | One per column boundary, full row height |
| Padding | First section had none on the left | Equal in every section |

| Width | Layout |
|---|---|
| Above 1100 px | 5 columns |
| 721 to 1100 px | 3 columns, then 2 |
| 431 to 720 px | 2 columns |
| 430 px and below | 1 column with a thin rule between sections |

The one column layout on narrow phones is a deliberate choice. Two columns at 320 to 390 px cannot hold "JANMA NAKSHATRA" and its icon on one line without shrinking the type.

Only four help icons exist. "Nakshatra lord" has no glossary entry, so it has no icon, and none was invented. The layout holds a fifth icon without change if an entry is added.

File changed. `backend/jyotisha/web/styles.css`. No values or sizes of the sample chart are written into the styles.

## 3. Tests

Chrome through Playwright. Three invented births giving one word and two word Nakshatras (Magha, Ardra, Purva Phalguni) and different Rashi and Lagna names.

| Check | Widths | Result |
|---|---|---|
| Expected number of columns, equal widths within 1.5 px | 320, 360, 390, 430, 600, 768, 820, 1024, 1280 px | Pass, 27 runs |
| Labels on one line across a row. Values start together. Descriptions start together | Same | Pass |
| Help icon on the label's line, within 14 px of it, inside the column | Same | Pass |
| No label clipped | Same | Pass |
| Dividers of one height, none at the start of a row | Same | Pass |
| No sideways scrolling, no console errors | Same | Pass |
| "Uttara Bhadrapada", "Vrishchika" and a long description injected. Columns keep place and width, rows stay aligned | 320, 768, 1280 px | Pass |
| Help text opens inside the card | Same | Pass |

Rendered card inspected by eye at 320, 820 and 1280 px.

Not tested. Safari, Firefox and physical phones. Subgrid needs Safari 16 or later, Chrome 117 or later, Firefox 71 or later. Older browsers fall back to independent rows, the earlier behaviour.

## 4. Confirmation step, version 0.9.1

### Cause

The confirmation step, Step 2 of 3, already used the same identity component as the Overview. It sat inside a 720 px container, while the layout rules of version 0.8.7 chose the number of columns from the width of the window. On a desktop window the rules chose five columns, the 720 px container gave each about 120 px, and the labels were cut with an ellipsis.

### Change

| Item | Before | Now |
|---|---|---|
| Width of the confirmation step | 720 px | 1,060 px at most, the same as the Overview content |
| What decides the number of columns | Width of the window | Width of the card itself, through a CSS container query |
| Label shortening | Ellipsis when squeezed | Removed. Labels are never shortened |
| Component | One function, `identityTiles`, called by both screens | Unchanged, and now the styles are one block as well |
| Order of the step | Heading, identity card, birth details, warnings, settings, actions | Unchanged |

| Card width | Columns |
|---|---|
| 1,000 px and above | 5 |
| 600 to 999 px | 3, then 2 |
| 420 to 599 px | 2 |
| Below 420 px | 1 |

Because the card now sizes itself, the Overview and the confirmation step behave identically at every window width.

Files changed. `backend/jyotisha/web/app.js`, `backend/jyotisha/web/styles.css`, tests. No calculation code.

### Tests

Four invented births. Bengaluru 1990, Chennai 1975, New York 1985, and London on a leap day at 11.58 pm.

| Check | Widths | Result |
|---|---|---|
| Five labels in full, none clipped, no ellipsis style | 320, 390, 430, 768, 820, 1024, 1280 px | Pass, 28 runs |
| Expected columns, equal widths, values and descriptions aligned per row | Same | Pass |
| Help icons on the label line | Same | Pass |
| Identity card and Birth details card the same width. 1,000 to 1,060 px on desktop | Same | Pass |
| Order of the step unchanged. Warnings shown where the engine returns them | Same | Pass |
| The five values, their descriptions and help terms identical on the confirmation step and the Overview | Same | Pass |
| Same column width on both screens at desktop | 1280 px | Pass |
| Values equal the engine's answer. One chart request, sent as entered | 1280 px | Pass |
| Help opens. Edit returns to the form with the details kept. Confirm opens the chart | 1280 px | Pass |
| No sideways scrolling, no console errors | All | Pass |

Rendered at 390, 820 and 1280 px and inspected by eye at 820 and 1280 px.

Container queries need Chrome 105, Safari 16 or Firefox 110, or later. Older browsers show five columns at every width.
