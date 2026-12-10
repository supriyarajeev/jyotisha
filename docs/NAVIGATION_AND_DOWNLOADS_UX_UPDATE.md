# Tab order and one place for downloads

Version 0.8.4.

## 1. Tab order

| # | Before | Now |
|---|---|---|
| 1 | Overview | Overview |
| 2 | Birth Chart | Birth Chart |
| 3 | Planets | Life Areas |
| 4 | Dasha | Ask Jyotisha |
| 5 | Life Areas | Dasha |
| 6 | Ask Jyotisha | Planets |
| 7 | Learn | Learn |
| 8 | Downloads | Downloads |
| 9 | Settings | Settings |

No tab was renamed or removed. Internal tab names are unchanged.

## 2. Addresses, Back and Forward

Before this version the application kept the open tab in memory only. There were no routes, so Back left the site and a link could not open a tab. This version adds the smallest thing that meets the brief.

| Item | Behaviour |
|---|---|
| Address | The open tab is written after a hash, for example `/#downloads`. A tab name and nothing else. No birth detail is ever placed in the address |
| Back and Forward | Move between the tabs visited |
| Direct link | Opening `/#downloads` in a browser that holds a saved, confirmed chart opens the Downloads tab once the chart is recalculated |
| Unknown name | Falls back to Overview |
| No saved chart | The landing page opens, as before. A link cannot show a chart that does not exist |

## 3. Download controls. Audit and outcome

| # | Location | Control before | Action before | Now |
|---|---|---|---|---|
| 1 | Overview, under the chart | Download your birth chart | Opened Downloads | **View downloads**, opens Downloads |
| 2 | Birth Chart, under the chart | Download Kundali (PDF) | Built and saved the Kundali | Removed. One **View downloads** button takes its place |
| 3 | Birth Chart, under the chart | This chart only, D1 (PDF) | Built and saved one divisional chart | Removed here. Moved to Downloads, row 8 |
| 4 | Birth Chart, under the chart | Print this page | Browser print dialog | Removed. The browser's own print command still works |
| 5 | Birth Chart, side card "Download" | Download Kundali (PDF), All three reports, paper size | Built and saved, or opened Downloads | Card removed |
| 6 | Downloads | Three report cards, Download PDF and View | Build and save, or open in a new tab | Kept. Shorter cards |
| 7 | Downloads | Download all three (ZIP) | Builds and saves a ZIP | Kept, in the "Other files" card |
| 8 | Downloads | None | None | One divisional chart, a selector and Download PDF |
| 9 | Life Areas, Ask Jyotisha, Dasha, Planets, Learn, Settings | No download control existed | None | None added |
| 10 | Ask Jyotisha, under each answer | Print | Browser print dialog for the answer | Kept. See section 5 |
| 11 | Landing page, "Three free PDF reports" | Text list, no buttons | None | Unchanged |
| 12 | Footer | No download link existed | None | None |

Outside the Downloads tab there are now exactly two controls that mention files, one on Overview and one on Birth Chart. Both read "View downloads" and both only change tab.

When View downloads is pressed on the Birth Chart while a divisional chart other than D1 is open, that chart is preselected in the single chart row and the "Other files" card is outlined and scrolled into view.

## 4. Downloads tab

| Element | Content |
|---|---|
| Heading | Your PDF reports |
| Subtitle | Three reports. Choose the level of detail you need. |
| One line of context | The birth the reports are for, and that each is built when Download PDF is pressed |
| Traditional Janma Kundali | Your one-page birth chart reference. PDF · 1 page, landscape |
| Essential Janma Patrika | Key chart details, planetary placements and current Dasha. PDF · 3 pages |
| Comprehensive Janma Patrika | Detailed chart analysis and interpretations across 16 areas of life. PDF · About 20 pages |
| Per report actions | Download PDF, and View, which already existed and opens the same file in a new tab |
| Other files | One divisional chart. All three as a ZIP. Paper size for the Kundali |

Removed from the tab. The four item feature list on each card, the file name line, the "Not generated yet" line, the fingerprint sentence and the long explanatory paragraph. A short "Downloaded today at" line appears on a card only after a download.

File names, report content, the report endpoints and the usage events are unchanged.

## 5. Exports that stay separate, and why

| Export | Why it is kept |
|---|---|
| One divisional chart PDF | It is a different file from the three reports, one page for any of the 13 divisional charts. Removing it would remove a function, which the brief rules out. It now lives only on the Downloads tab |
| ZIP of all three | The same three reports in one file. Lives only on the Downloads tab |
| Print under an answer in Ask Jyotisha | It prints the answer on screen through the browser. It builds no report and saves no file, so it is not a download route |

## 6. Test results

Chrome through Playwright. Full suite 974 passed, 0 failed, 1 skipped.

| # | Check | Test | Result |
|---|---|---|---|
| 1 | Overview, View downloads | `DL 001`, `E2E 014` | Pass |
| 2 | Birth Chart, View downloads | `DL 001`, `E2E 013` | Pass |
| 3 | Life Areas, View downloads | `DL 001` | No download control exists there. Confirmed none |
| 4 | Ask Jyotisha, View downloads | `DL 001` | No download control exists there. Confirmed none |
| 5 | Any other page | `DL 001` walks all eight other tabs | Pass. Two controls in total, both "View downloads" |
| 6 | Each of the three PDFs from Downloads | `DL 001`, `E2E 014` | Pass. Correct file names, valid PDFs |
| 7 | Browser Back and Forward | `NAV 002` | Pass |
| 8 | Mobile navigation | `NAV 001` at 320 and 390 px, `MOB 001` at 11 sizes | Pass. No sideways scrolling |
| 9 | Direct access to Downloads | `NAV 002` | Pass |
| 10 | Repeated clicks and downloads | `DL 001`, each report twice | Pass. Six requests for six downloads |
| 11 | No report built by navigation | `NAV 002`, `DL 001` | Pass. Zero report requests before a Download PDF press |
| 12 | Active tab marking | `NAV 001` | Pass. Exactly one marked tab on each of nine tabs |
| 13 | Console errors | All of the above | None |
| 14 | Report content preserved | `E2E 014`, `KUN`, `PDF`, `ESS` groups | Pass. No report code was changed |

Not tested. Safari, Firefox and physical phones.
