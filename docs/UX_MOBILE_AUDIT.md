# Mobile audit, version 0.7.0

## Viewports tested by automation, test MOB 001

320, 360, 375, 390, 414, 430, 768, 820 and 1024 pixels wide, phone landscape at 844 by 390, and desktop at 1366. Eleven sizes. Each runs the journey through all nine tabs with real taps and two real downloads.

| Check at every size | Result |
|---|---|
| Sideways page scrolling on 11 screens | None |
| Planet spilling out of its sign in the chart | None |
| Planet label size in the chart | 13 pixels or more |
| Buttons, selects, inputs and summaries under 44 pixels tall | None, apart from planet buttons inside the chart |
| Dasha periods tappable | 44 pixels or taller |
| Enlarged chart below 900 pixels | Opens at 600 pixels or wider inside its own scrolling frame |
| Life area cards in one column at 430 pixels and below | Yes |
| Downloads tab, three cards and an Essential download | Works |
| Console errors | None |

## Phone specific design

Planets appear as ten expandable cards in place of a table. The Dasha timeline becomes a wrapped list of nine periods. The traditional detail of a planet starts closed. The navigation row scrolls sideways within itself and Downloads is also reachable from the Overview.

## Open items

| ID | Severity | Item |
|---|---|---|
| M 01 | Medium | Not tested on a physical iPhone or Android phone. Testing used Chrome with phone viewports and touch emulation |
| M 02 | Low | The navigation row shows about four of nine tabs at 390 pixels, with no visible hint that it scrolls |
| M 03 | Low | Sign names inside a 300 pixel chart are 9 to 11 pixels tall. The enlarged view shows them at full size |
| M 04 | Low | Planet buttons inside the chart are 25 to 30 pixels on the narrowest phones. Each planet is also a full size card |
| M 05 | Low | Safari and Firefox not tested |
