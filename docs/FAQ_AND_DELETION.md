# Home page questions and deleting birth details

Version 0.12.5.

## 1. Deletion, verified before the FAQ was written

### What the application stores

| Where | What | Verified by |
|---|---|---|
| The visitor's browser, one storage entry named `jyotisha.profile.v1` | Date, time and place of birth with coordinates and time zone, the calculation settings, and whether the details were confirmed. Inputs only. No chart or reading is ever saved | Reading `save()` and test E2E 010 |
| The open page, in memory | The chart, readings, life areas and Ask Jyotisha questions. Gone when the page closes | Reading the page state |
| Cookies, session storage, other storage | Nothing | Test FAQ 002 counts them |
| The server | Nothing about a visitor. No database, no files, no saved requests. The memory log lines added in 0.12.4 carry no birth detail | Reading the server code and test MEM 004 |
| AI services or other outside companies | Nothing is sent. There is no AI service in the product | Reading the code and the existing privacy tests |

### What the Settings action did before this release

It worked. It removed the storage entry, cleared the page and returned to the home page. Four gaps were found.

| # | Gap | Fix |
|---|---|---|
| 1 | One press deleted at once, with no explanation and no confirmation | A two step control. The first press lists what is removed and what is not. The second deletes. "Keep them" cancels |
| 2 | Nothing said that it had happened | A notice on the home page. "Your birth details have been deleted from this browser." |
| 3 | The action was reachable only from Settings, which needs the chart to open. With the service down, saved details could not be deleted | The same control appears on the home page, under the deletion question, whenever details are saved |
| 4 | Another open tab of the site kept showing the chart | Other tabs are cleared at the same moment, without a reload |

A fifth fault was found on the way. A chart saved with "I am not sure of the exact time" and no time entered did not reopen after a reload. Fixed.

### What deleting removes and does not remove

Removes. The storage entry above, the calculation settings, and the chart, readings and questions open in the page, in every open tab.

Does not remove. PDF reports already downloaded, which are files on the visitor's device. Details saved in another browser or on another device. There is nothing on the server to remove, and the deletion makes no request to it.

Deletion is permanent for that browser. There are no profiles, backups or cached interpretations to outlast it.

## 2. The FAQ

Thirteen questions in an accordion on the home page, after "Three free PDF reports" and before the closing section with the final call to action. All answers start closed. Closed, the section is about 880 px tall on a desktop and a 390 px phone.

Eleven answers use the wording supplied in the brief. Two were written from the implementation.

**How can I delete my birth details?** Says where the action is, what it removes, that the server holds nothing, and that downloaded PDFs and other browsers or devices are not affected. When details are saved it offers the delete control in place. When none are saved it says so.

**Is my birth information private?** Says the details are saved only in the visitor's browser, are sent to the server to calculate and are not saved there, that there are no accounts and no name, email or phone is asked for, and that nothing goes to an AI service, advertiser or other outside company. It then states two limits. The hosting company may keep routine technical logs, which can include a city name typed into the place search. And anyone using the same browser on the same device can open the saved chart until the details are deleted. If visit counting is switched on, one more sentence says so.

No answer promises a loading time, names the hosting company or makes a security guarantee. Test FAQ 001 checks for those words.

## 3. One point about the supplied wording

The answer to "Why is the website sometimes slow to load?" says the hosting service "needs to restart". The brief also asks that technical infrastructure not be exposed to visitors. I kept the supplied sentence, since it names no company or technology. Say so if you would rather it read "the service needs a moment to start".

## 4. Tests

| ID | What it proves |
|---|---|
| FAQ 001 | 13 questions in order, all closed, between the reports section and the final call to action. Opens by click and by keyboard. Compact. No fixed time, company name or security guarantee in the answers. The privacy answer states its limits. Desktop, 390 px and 320 px |
| FAQ 002 | From Settings. The confirmation lists what is and is not removed. "Keep them" removes nothing. Confirming removes the storage entry, leaves no cookie or other storage, makes no request to the server, shows the notice, empties the form, and the chart does not come back after a reload |
| FAQ 003 | With the service down and details saved, the home page offers the delete control and it works, on a 390 px phone |
| FAQ 004 | Deleting in one tab clears a second open tab without a reload |
| FAQ 005 | Details saved with an unsure time reopen after a reload |
| E2E 010 | Updated for the two step control |

## 5. Not covered

1. The browser's own records, such as its history of visited pages or its downloads list, are outside the application's reach.
2. The hosting company's logs are outside the application's control. The policy now says what they may contain.
3. Safari, Firefox and physical phones were not tested.

## Version 0.12.6. A quieter reports section and a fully collapsible FAQ

Measured in Chromium at 1366, 820 and 390 px wide, before on 0.12.5 and after on 0.12.6.

Scope. The reports section and the questions section of the home page only. The hero, navigation, feature descriptions, final call to action, every answer and the delete control are unchanged.

### What changed

| Part | Before | After |
|---|---|---|
| Reports section height, desktop | 182 px | 172 px |
| Reports section height, 390 px phone | 285 px | 276 px |
| Three report options | centred in equal columns, each at a different left edge | one centred row, icon and text aligned the same way in each |
| Free indicator | outlined pill badge on its own | plain small word sharing one line with "Download, save and revisit anytime." |
| Space between the reports and the questions | none between the two boxes, the heading sat directly under the reports | 40 px desktop, 33 px tablet, 32 px phone, with one thin divider |
| Questions section on load | 13 rows, 759 px desktop, 860 px phone | one row, 82 px desktop, 104 px phone |
| Questions heading | 29.6 px on desktop, centred | 19.2 px, left aligned with the questions |
| Question text | weight 600 | weight 500, 600 only while open |
| Plus and minus | 1.2 rem jade | 1 rem slate |
| Reading width of an answer | 70ch | 60ch, about 75 characters a line |

### How the section behaves

1. Every fresh load starts closed. Only the heading, the line "Quick answers about using My Janma Patrika.", the count and a chevron show.
2. The whole row is one button with `aria-expanded` and `aria-controls`. Click, Enter and Space all work. The chevron turns when open.
3. The count ("13 questions") is counted from the list, so it follows any later change. It is hidden under 560 px to keep the row calm.
4. Opening and closing takes 0.25 s. Under the reduced motion setting there is no movement.
5. While closed the questions are taken out of the page, so the keyboard and screen readers skip them.
6. Nothing about the open state is saved. Within one visit the state survives a redraw of the home page, which happens when the sample chart arrives. Without that, a visitor who opened the section early saw it snap shut.
7. Questions sit under four quiet labels. Getting started (3), Birth details and website (2), Reports and privacy (3), Understanding your chart (5). All 13 questions and answers are word for word as before. Only the order changed, to match the grouping in the brief.

### Choices made where the brief left room

1. Two subtitles were given. The later one is used, "Quick answers about using My Janma Patrika."
2. The report line reads "One-page Janma Kundali", as written in the brief. It read "One-page Kundali" before.
3. The gold rule between the questions and the final call to action is kept, because that belongs to the next section.

### Tests

FAQ 001 (four sizes), FAQ 006 (click, chevron, Enter, Space, focus order, fresh load), FAQ 007 (redraw keeps state, reduced motion), plus the reports section test at eight sizes.

## Version 0.12.7. One closing line under the three reports

The Free word and its dot are removed. The section now ends with a single centred sentence, "All three reports are included — download, save and revisit anytime.", in the secondary text colour at 14.7 px. It sits on one line from tablet width up and breaks into two even lines on phones, after the dash. The three report options, their descriptions and the rest of the home page are unchanged. Section height is 175 px on desktop and 301 px on a 390 px phone, where the sentence takes a second line.

### Three levels in the questions section, also in 0.12.7

| Level | What shows | How it behaves |
|---|---|---|
| 1. Section | heading, subtitle, "13 questions", chevron | closed on every fresh load. The whole row is one button |
| 2. Categories | Getting started (3), Birth details and website (2), Reports and privacy (3), Understanding your chart (5) | all closed when the section opens. One open at a time. Each is a button with `aria-expanded` and `aria-controls` |
| 3. Questions | the questions of the open category only | one answer open at a time. Closing or changing category closes its answer |

Heights measured in Chromium. Closed 82 px desktop and 104 px phone. Section open with four category rows 294 px desktop and 316 px phone. The 0.12.5 list of thirteen rows was 759 px and 860 px.

Details that matter.

1. A category button and its panel are siblings, so a click on a question or an answer cannot reach the category control.
2. Other answers close in the same instant a question is clicked, not a moment later.
3. Closed panels are removed from the page after the 0.25 s movement, so Tab moves from category to category and skips hidden questions.
4. Questions step in 14 px under their category. There are no cards, backgrounds or nested borders. Dividers are single thin lines.
5. All 13 questions and answers are unchanged, word for word. The delete control inside "How can I delete my birth details?" works as before.
6. Nothing is stored. Within a visit the open section, category and question survive a redraw of the home page.

Tests. FAQ 001 at four sizes, FAQ 006 by click and by keyboard at two sizes, FAQ 007 for redraw and reduced motion, FAQ 002 and 003 for deletion through the new levels.

A test correction. ERR 008 picked the first button in the suggestion list after Try again, which on a cold first search is still the Try again control for about half a second. The test now waits for a city. The page itself behaved correctly.
