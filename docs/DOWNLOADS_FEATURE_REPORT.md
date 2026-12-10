# Downloads feature report, version 0.7.0

## What was built

| Item | Detail |
|---|---|
| Downloads tab | Ninth tab in the main navigation, between Learn and Settings. Heading "Your birth chart reports" |
| Entry from Overview | "Download your birth chart" button under the chart |
| Three cards | Traditional Janma Kundali, Essential Janma Patrika, Comprehensive Janma Patrika |
| On each card | Title, description, contents, file format, page count, file name, last generated time, Download PDF, View |
| ZIP | "Download all three (ZIP)", from `POST /v1/reports.zip`. The three PDF buttons do not depend on it |
| File names | `Janma-Kundali.pdf`, `Janma-Patrika-Essential.pdf`, `Janma-Patrika-Comprehensive.pdf`, `Janma-Patrika-Reports.zip` |
| Birth details and fingerprint | Shown at the top of the tab and in each card's status line after generation |

## Behaviour

1. No report is cached anywhere. Each press sends the birth details to the engine, which calculates the chart again and builds the PDF in memory. A report therefore cannot be out of date.
2. Editing birth details or settings clears the "last generated" lines, because the earlier files belong to the earlier chart.
3. The button shows a preparing state until the whole file has arrived. "Saved to your Downloads folder" appears only after that.
4. On failure the card shows the reason, states that nothing was saved, and the button reads "Try again".
5. Before any page is drawn, `report.verify_export` recomputes every sign of every divisional chart from the recorded longitudes and compares it with what would be printed. It also checks the birth identity against the Moon and Lagna, and every Dasha boundary for gaps. A difference stops the export with an `export_mismatch` error.
6. Every report prints the 16 character calculation fingerprint. The response carries it in `X-Report-Fingerprint`.

## Evidence

| Test | What it shows |
|---|---|
| E2E 014 | Three downloads from the tab, file names, page counts, one fingerprint on screen and in all three PDFs, every planet's degrees in all three, ZIP contents |
| E2E 015 | A failed report shows an error, never a saved state, and the retry works |
| EXP 001 | The three PDFs and the three files inside the ZIP agree on fingerprint, positions, Nakshatra, Lagna and Dasha date |
| EXP 002 | Four kinds of tampered data are each refused |
| EXP 003 | The fingerprint changes with node type, ayanamsha, time, place and date |
| MOB 001 | The tab and an Essential download at 11 viewport sizes |

## Limits

View opens the PDF in a new browser tab. On some phones the browser downloads it instead. Downloads on a physical iPhone or Android phone were not tested.
