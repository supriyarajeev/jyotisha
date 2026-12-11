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
