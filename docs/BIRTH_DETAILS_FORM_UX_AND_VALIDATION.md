# Birth details form. Guidance and validation

Version 0.8.3.

## 1. Root cause of the stale birthplace error

The form had one shared red message block. Pressing Calculate my chart without a confirmed place wrote "Please choose the place of birth from the list." into it. The block was hidden again in only two places, the next press of Calculate and the manual coordinates button. Selecting a suggestion set the place correctly, with coordinates and time zone, and never touched the block. The selection was valid and the message was left over.

## 2. Changes

| Area | Before | Now |
|---|---|---|
| Validity | Checked inside the submit handler only | One `check()` function. The button, the notes and the submit handler all read it |
| Place state | Stored as an object, separate from the text | Unchanged, and now the only test of a confirmed place. Visible text is never used |
| Selecting a place | Left old messages on screen | Clears the place note and the form message, and cancels pending searches |
| Editing after selection | Change link cleared the place | Same, and the button disables until a new suggestion is selected |
| Date | No guidance | Hint line. MM/DD/YYYY for a United States browser. Otherwise the order the box shows |
| Date checks | Required, future, before 1201 | Same, plus a real calendar date check. No lower limit other than the ephemeris range that begins in 1201 |
| Place hint | Technical wording | "Start typing your birthplace and select a suggestion from the list. This lets us determine the correct coordinates and historical timezone." |
| Time hint | Longer wording | "Enter the local clock time at your birthplace, as recorded on your birth record. Example: 06:30 AM." |
| Calculate button | Always enabled | Disabled until date, place and time are valid |
| Helper under the form | None | "To calculate your chart, enter a valid birth date, select your birthplace from the suggestions, and provide your local birth time." Then "Your details are ready." in jade |
| Missing field | Red block after pressing Calculate | Quiet grey note under the field, only after the field has been visited |
| Invalid field | Red block | Red note under that field, red border, `aria-invalid` |
| Valid field | No sign | Jade border |
| Server failure | Same red block, with a status code | Own wording, never phrased as an input mistake. See `PRODUCTION_502_INVESTIGATION.md` |
| Duplicate submission | Button disabled while sending | Same, plus a `sending` guard |

Typography, palette, layout, numbered steps and button styling are unchanged.

## 3. Two decisions that differ from the brief

| Item | Brief | Done | Reason |
|---|---|---|---|
| Example time | A different example | 06:30 AM | 06:30 is the invented test birth used throughout the project, so one example is used everywhere |
| Empty time with "I am not sure of the exact time" ticked | May be allowed | Still requires a best estimate | The engine cannot calculate without a time, and any substitute such as noon would be arbitrary. The note now says "No time is assumed for you" and explains that Lagna, houses and some divisional chart readings may be less reliable |

The entered clock time is sent exactly as typed, with the IANA zone of the birthplace. UTC is resolved in the engine from that zone's history for the birth date. The browser's own time zone plays no part (`FORM 002`, `GEO 005`).

## 4. Test cases

| # | Case | Test | Result |
|---|---|---|---|
| 1 | All fields valid | `FORM 001`, `PLACE 001` | Pass |
| 2 | Missing date | `FORM 001` | Pass. Button disabled |
| 3 | Invalid date | See note | Blocked by the browser |
| 4 | Future date | `FORM 002` | Pass. Red note, button disabled |
| 5 | Missing birthplace | `FORM 001`, `E2E 002` | Pass |
| 6 | Typed birthplace without selection | `PLACE 004` | Pass. Exact required sentence, not red |
| 7 | Valid selected birthplace | `PLACE 001` | Pass. No stale message |
| 8 | Edit birthplace after selection | `FORM 001` | Pass |
| 9 | Valid manual coordinates | `PLACE 005` | Pass |
| 10 | Missing time | `E2E 002`, `FORM 001` | Pass |
| 11 | Invalid time | See note | Blocked by the browser |
| 12 | Valid time | `FORM 002` | Pass. Sent as entered |
| 13 | Uncertain time ticked | `FORM 001`, `E2E 003` | Pass |
| 14 | Engine unavailable | `ERR 002`, `ERR 005` | Pass |
| 15 | Engine waking | `ERR 001`, `ERR 004` | Pass. Details survive and the chart is generated |
| 16 | Correct all errors after invalid data | `FORM 002` | Pass |

Note on cases 3 and 11. Chrome's date and time boxes refuse an impossible value such as February 30 or 25:00 before the page sees it, so an automated test cannot type one. The page still checks for it, through the browser's `badInput` flag and its own calendar check, and leap days were tested as accepted (February 29 of 2000 and 1996).

Leap years and old dates tested as accepted. 2000-02-29, 1996-02-29, 1850-06-15, 1201-01-01.

## 5. Not tested

Safari, Firefox and physical phones. Their native date and time pickers differ from Chrome's.

## Final polish, version 0.12.1

A targeted refinement of the same form. Layout, palette, numbered steps, date and time controls, autocomplete and the coordinates alternative are all kept.

### What changed

| Part | Change |
|---|---|
| Hierarchy | Step headings are larger and bolder. All three inputs share one height (50 px), one border and one light tint, and turn white with a jade ring on focus |
| Date | Darker border and text, more visible calendar icon, more readable hint. The hint reads "Use the calendar, or type the date as MM/DD/YYYY." where the browser shows dates in that order. In other regions it still describes the order the box shows, because telling a reader in India or Britain to type the month first would be wrong |
| Place, before selection | A pale teal instruction with a location pin appears from the second letter. "Please select your birth city from the suggestions below." A separate line with a spinner says "Searching for cities… The first search may take a little longer." Suggestions show the city, region and country in bold with coordinates and time zone beneath |
| Place, after selection | The card keeps its tint, border and LOCATION CONFIRMED label, now with a small tick. The city is the largest text, region and country follow on the same line, coordinates and time zone sit below in smaller type. Change is a proper button, 44 px high |
| Change | Removes the confirmed place, its coordinates and its time zone, and any earlier choice about a repeated clock hour. The search box returns with the old text selected, so typing replaces it |
| Stale suggestions | When the typed text changes to something the listed options were not found for, the options are removed at once and any answer still on its way is dropped. A suggestion for old text can no longer be chosen by a quick Enter |
| Time | Same refinements as the date. The "I am not sure of the exact time" option is now a full width row that tints when ticked |
| Unsure of the time | Ticking the option now satisfies the time requirement. See the decision below |
| Instruction above the button | Replaced with the short text from the brief. Once a place is confirmed the sentence about selecting a location is dropped |
| Button | The disabled state is flat grey with grey text. The enabled state is the dark primary button. While calculating it stays dark with its spinner |

### One decision to confirm

Until now the form said "No time is assumed for you" and required an estimate even when the reader was unsure. The brief asks that a precise time not be required once the unsure option is chosen. The chart calculation cannot run without a time, and its logic was not to change. So when the option is ticked and the time is left blank, the form sends 12:00 noon and says so, both on the form and beside the time sensitivity table after the calculation. If a time is entered, that time is used as the estimate. Noon is the usual stand in. With it the Moon sign and Nakshatra are usually right, and the Lagna and houses cannot be relied on.

### Tests added

| ID | What it proves | Sizes |
|---|---|---|
| FORM 003 | With a slow search the loading line and the instruction both show, as separate elements in the right order. The instruction is not an alert. Eight Springfields are told apart by region. No instruction is shown when nothing is found | desktop, 390 px |
| FORM 004 | The confirmed card shows city, region, country, coordinates and time zone, with the city largest. Nothing overflows. Change clears everything and returns focus to the search. A second city can be chosen, and its coordinates and time zone are what reach the calculation | desktop, 390 px, 320 px |
| FORM 005 | Ticking the unsure row enables the button without a time, and 12:00 is what is sent | 390 px |
| FORM 006 | The three inputs have equal height and border. Focus is visible. A city can be chosen with the keyboard alone. The enabled and disabled buttons differ in colour. A date error appears next to the date | desktop |

FORM 001, E2E 002, PLACE 004 and FORM 002 were updated for the new wording.

### Not tested

Safari and Firefox, where the native date and time controls look different. Physical phones. A screen reader.
