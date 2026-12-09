# Privacy

## What is collected

| Data | Collected | Where it lives |
|---|---|---|
| Date, time and place of birth | Entered by the visitor | In the visitor's own browser. Sent to the server only to calculate, never stored there |
| Name, email, phone | Not asked for | Nowhere |
| Questions and answers | Typed by the visitor | In the page only. Gone when the page closes |
| Accounts and passwords | None exist | Nowhere |
| Cookies, analytics, advertising, tracking | None | Nowhere |

## What the server does

It receives a calculation request, computes the result in memory, returns it and keeps nothing. It has no database. Responses carry `Cache-Control: no-store`. The server is started with access logging turned off. The hosting provider may keep ordinary technical logs of its own.

## What never happens

1. No birth detail is sent to an AI service or any other outside company.
2. No birth detail, chart or report is part of the public source code. Automated tests enforce this.
3. The downloaded Kundli PDF is created on request and handed to the visitor. No copy is kept.

## Visitor controls

Settings, then Delete my birth details, removes everything the application saved in the browser.

## For the operator

Do not add analytics, logging of request bodies, or a database without updating this file and the Privacy and terms page in the application. Do not save charts, screenshots or exports inside the repository folder.
