# Privacy

## What is collected

| Data | Collected | Where it lives |
|---|---|---|
| Date, time and place of birth | Entered by the visitor | In the visitor's own browser. Sent to the server only to calculate, never stored there |
| Name, email, phone | Not asked for | Nowhere |
| Questions and answers | Typed by the visitor | In the page only. Gone when the page closes |
| Accounts and passwords | None exist | Nowhere |
| Cookies, advertising | None | Nowhere |
| Visit counts | Off by default. Optional, see below | GoatCounter, only if the operator switches it on |

## What the server does

It receives a calculation request, computes the result in memory, returns it and keeps nothing. It has no database. Responses carry `Cache-Control: no-store`. The server is started with access logging turned off. The hosting provider may keep ordinary technical logs of its own.

Two things are held in memory between requests, and neither concerns a visitor. The landing page sample chart, which is calculated for an invented birth. And a table of when the slow planets next change sign, which depends on the sky and the settings only and is the same for everyone. A test checks that this table holds no birth detail.

## What never happens

1. No birth detail is sent to an AI service or any other outside company. This holds with visit counting on.
2. No birth detail, chart or report is part of the public source code. Automated tests enforce this.
3. The downloaded Kundli PDF is created on request and handed to the visitor. No copy is kept.

## Optional visit counting

Visit counting is off unless the operator sets `JYOTISHA_GOATCOUNTER_CODE`. When it is on, the page loads the GoatCounter script and sends a fixed screen name such as `/app/dasha` or a fixed event name such as `chart-created`. GoatCounter also records the referring site, browser type, screen size and country. It sets no cookies. Birth details, charts, questions and answers are never sent to it, and an automated test enforces that only fixed names are passed. When counting is on, the Privacy and terms page in the application says so.

## Visitor controls

Settings, then Delete my birth details, removes everything the application saved in the browser.

## For the operator

Do not add analytics, logging of request bodies, or a database without updating this file and the Privacy and terms page in the application. Do not save charts, screenshots or exports inside the repository folder.
