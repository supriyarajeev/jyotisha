# Usage analytics

GoatCounter is the only counter. It is off unless `JYOTISHA_GOATCOUNTER_CODE` is set on the server.

## Events

Every event is sent by one function, `trackEvent` in `web/app.js`, with `event: true` and `no_session: true`, so each successful action counts, including repeats by one visitor.

| Event name | Sent when | Not sent when |
|---|---|---|
| `birth-chart-generated` | The birth form was submitted, the engine returned a valid chart and the birth identity screen was shown | Opening the site, the sample chart, an invalid form, a failed calculation, the sample chart experience, a reload of a saved chart, a change of settings, moving between tabs |
| `pdf-download-option-1` | Option 1, the Traditional Janma Kundali, arrived in full and was handed to the browser | The request failed |
| `pdf-download-option-2` | Option 2, the Essential Janma Patrika. Same rule | Same |
| `pdf-download-option-3` | Option 3, the Comprehensive Janma Patrika. Same rule | Same |
| `pdf-download-all-zip` | The ZIP of all three arrived | Same |
| `pdf-download-single-chart` | A single divisional chart PDF arrived | Same |
| `question-asked` | A question was answered in Ask Jyotisha | |

Total PDF downloads is the sum of the three `pdf-download` report events, plus the ZIP and single chart events if those are to be included. In GoatCounter, type `pdf-download` in the path filter to see them together.

View in the Downloads tab opens a report without counting a download.

## What is never sent

Only the fixed names above and the screen name of a page view. No name, date, time, place, coordinate, position, sign, Nakshatra, fingerprint, question text or file content. `test_privacy.py` checks that the event list is exactly these names and that no event is built from chart or form data. GA 002 checks the payloads in a browser.

## Verification

GA 001 and GA 002 run the whole table of cases against a recorder standing in for GoatCounter. They show that repeats count separately, failures do not count, and the site works with the counter absent.

Not verified. The events have not been observed in the real GoatCounter dashboard. That needs the owner to generate a chart and a download on the live site and look at the dashboard. An event measures that a download started in the browser. It cannot show that a file was saved or opened.
