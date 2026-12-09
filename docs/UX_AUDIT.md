# UX audit

Audit date 9 December 2026. Reviewed as a first time visitor at three sizes. Desktop 1366 by 850, tablet 820 by 1100, phone 390 by 800. Chrome, driven by Playwright. The birth used is invented, 15 January 1990, 6.30 am, Bengaluru.

Method. A script opened all 14 screens at each size, 42 screens in total, saved a full page image of each, and recorded console errors, failed requests and whether the page was wider than the window. The same walk was repeated after the changes. Images are not stored in the repository, by the project's privacy rule on images. Every issue below has steps that reproduce it and, where one exists, an automated test.

## 1. Scores

| Measure | Before | After |
|---|---|---|
| Screens reviewed | 42 | 42 |
| Console errors | 0 | 0 |
| Failed requests | 0 | 0 |
| Screens that scroll sideways | 2 | 0 |
| Chart centre text clipped at tablet width | Yes | No |
| Rows of navigation on a phone | 3 | 1 |
| Steps from landing page to a chart | 4 screens, 3 inputs | Unchanged |
| Taps from dashboard to a life area reading | 3 | 1 |

## 2. Issues

| ID | Severity | Screen | Steps to reproduce | Before | Expected | Root cause | Correction | Status |
|---|---|---|---|---|---|---|---|---|
| U 01 | High | My Kundli, Planetary Positions | Open either tab at 820 px wide | Page is 1019 px wide. The footer and table run off the right edge | Page fits the window | The 11 column table became cards only under 720 px | The table sits in its own sideways scrolling frame from 721 px up | Fixed. E2E 009 |
| U 02 | Medium | Landing | Open the site | A headline, one paragraph and two text cards. No chart, no steps, no list of what you get. Second button says "Explore My Janma Patrika" and only scrolls | A visitor understands in one screen what it is, what it costs, what to do, and what they will see | The page was written before the product had its features | New page. Headline in plain words, one main button, four reassurance points, 3 steps, a live sample chart, 7 point feature list, 16 life area tags, method table, expectations and disclaimer | Fixed. E2E 001 |
| U 03 | Medium | My Kundli | Open at 820 px, look at the chart centre | The date line is cut at the top and the last lines are hidden | All centre text visible | Font size followed window width while the chart sat in a half width column | Chart text now scales with the chart's own width | Fixed. E2E 009 |
| U 04 | Medium | Any, after idle | Leave the page open 20 minutes on the free host, then calculate | Spinner, then "Could not reach the calculation service" | Automatic retry and an explanation of the wait | No retry | 3 retries, and a notice after 4 seconds | Fixed. E2E 013, E2E 014 |
| U 05 | Medium | Start, returning visitor | Confirm a chart, reload | Landing page shows, then jumps to the dashboard. If the calculation fails, the landing page stays with no explanation | A loading state, then the chart, or a clear message | The landing view rendered while the chart was recalculated | "Opening your saved chart" state. Error message with Try again | Fixed. E2E 015, E2E 016 |
| U 06 | Medium | Birth form | Enter the date 1 January 2099 | A chart is calculated | "The date of birth is in the future" | Form validation was off and the server had no check | Checked in the form and on the server. The date picker stops at today | Fixed. E2E 004 |
| U 07 | Medium | Ask My Astrologer | Ask about career, then tap "Which rules support this?" | The same answer again | An answer about what the reading rests on | The focus changed only a hidden section | New first block "What this reading is based on" | Fixed. REG 048 |
| U 08 | Medium | Ask My Astrologer | Ask about career, then type random letters | The career reading again | "I could not match that question" | Unknown text was treated as a follow up | Follow ups now need a follow up word | Fixed. E2E 012 |
| U 09 | Medium | Dashboard | Open the dashboard | No way to reach a reading except through the Ask tab. A beta feature list fills the right column | Clear paths into each analysis | Layout | "Explore your reading" card with 11 one tap shortcuts. Feature list moved to Settings | Fixed. E2E 011 |
| U 10 | Low | Dashboard | Read the dashboard | Calculated facts and interpretation are not told apart | A visible distinction | Not designed | Two section labels. "Calculated from your birth details" above the facts, "Traditional interpretation" above the readings | Fixed. E2E 011 |
| U 11 | Low | All tabs, phone | Open any tab at 390 px | Navigation takes 3 rows | One row | Wrapping | One row that scrolls sideways | Fixed |
| U 12 | Low | Landing, dashboard, Kundli | Compare the tops of side by side cards on desktop | Right card sits 20 px lower | Aligned | A margin meant for stacked cards | Margin removed inside grids | Fixed |
| U 13 | Low | Birth form | Lose the connection and submit | "Check that it is running, then try again" | Wording for a visitor | Developer text | "Please check your internet connection and try again" | Fixed |
| U 14 | Low | Footer | Read the footer | A "Source code" link | Removed at the owner's request, credit line added | Owner decision | Link removed. "Developed by Supriya Rajeev" added | Fixed. E2E 002 |
| U 15 | Low | My Kundli, phone | Scroll the Kundli tab at 390 px | The page is about 6000 px tall because all ten positions are listed as cards | Shorter | The table becomes one card per point | Not changed. The same list is one tap away on Planetary Positions | Open. K 08 |
| U 16 | Low | Navigation, tablet and phone | Look at the navigation row | "Settings" is off the right edge with no hint that the row scrolls | A fade or arrow | Not designed | Not changed | Open. K 08 |
| U 17 | Low | My Kundli, narrow chart | Chart at 315 px wide | Centre text is complete but about 8 px tall | Larger | Ten lines share a small square | Not changed. Planet labels stay at 10 px or more, held by E2E 009 | Open. K 08 |

Totals. High 1, Medium 8, Low 8. Fixed 14. Open 3, all Low.

## 3. Screen by screen

| Screen | Verdict after changes | Notes |
|---|---|---|
| Landing | Good | Main button appears twice, at the top and after the feature list. The sample chart is drawn by the real engine for an invented birth and says so |
| Navigation | Good on desktop, acceptable on small screens | See U 16 |
| Birth form | Good | Three numbered inputs. Each missing or invalid detail gets its own message. E2E 003, E2E 004 |
| Location | Good | Type ahead with region and time zone on each choice. Same named cities are listed apart. An unknown town offers coordinate entry. E2E 005, E2E 006 |
| Date and time | Good | Native pickers. Repeated hour at a clock change asks which one. Skipped hour is refused with a reason |
| Confirmation | Good | Shows Rashi, Nakshatra, Pada, lord, Lagna, the time zone used and warnings. "Something is incorrect" returns to the form with values kept. E2E 007 |
| Kundli | Good | Fixed sign layout, ten points, retrograde mark, Lagna shaded. Chart and table agree. E2E 010 |
| Planetary positions | Good | 11 columns, glossary below. Scrolls in its own frame on mid sized screens |
| Dasha | Good | Nine Mahadashas, the current one open and marked Now. E2E 019 |
| Divisional charts | Good | 13 chips, each with its use and method, and a birth time warning on the fine divisions |
| Life area readings | Good | Direct answer first, then what helps, what to watch, timing. Rating shown as a plain word |
| Yoga explanations | Improved | Plain description plus a table of rule against chart evidence, with weakening factors |
| Ask My Astrologer | Good | Starter questions, follow up chips, blank input ignored. E2E 012 |
| Learn Jyotisha | Good | 11 lessons built from the visitor's chart |
| Settings | Good | Changes recalculate at once and survive a reload. E2E 008 |
| Privacy and terms | Good | Opens from every screen. E2E 017 |
| Errors, loading, empty states | Improved | See U 04, U 05, U 13 |

## 4. Design direction

| Requirement | State |
|---|---|
| Warm ivory background | `#faf6ee`, unchanged |
| Midnight indigo type | `#1f2a56`, unchanged |
| Muted emerald and antique gold accents | `#3e7c6a` and `#b08a4f`, unchanged. New elements use the same variables |
| Legible modern type | Serif headings, system sans body, 16 px base |
| Restrained traditional detail | The South Indian chart is the visual centre. Gold corner on the Lagna, numbered step medallions with a gold ring. No ornament beyond that |
| Consistent cards and spacing | One card style, one radius, one shadow. Alignment fault U 12 fixed |
| Iconography | Kept minimal. Tick marks and dots drawn in CSS. No icon library is loaded, which keeps the page free of outside requests |

No full redesign was done. Existing screens keep their structure. The landing page is the one screen rebuilt, as asked.

## 5. Accessibility notes

| Check | Result |
|---|---|
| Keyboard focus visible | Yes, 3 px gold outline |
| Touch targets | Buttons 44 px or taller. Chart labels 20 to 26 px, which is below the 44 px guideline and inherent to a 4 by 4 chart on a phone |
| Chart for screen readers | Each planet is a button with a spoken label such as "Moon in Simha" |
| Motion | Spinner stops under the reduced motion setting |
| Live regions | Errors use `role="alert"`. The waiting notice and loading state use `role="status"` |
| Not tested | Screen reader walk through, colour contrast measurement, Safari and Firefox. See K 11 |
