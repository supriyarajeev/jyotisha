# GoatCounter tracking test report

Version 0.8.1. The existing GoatCounter site and configuration are unchanged. No other analytics service is used.

## Events

| Event | Sent when |
|---|---|
| `birth-chart-generated` | The birth form was submitted, the engine returned a valid chart, and the birth identity screen was shown |
| `pdf-download-option-1` | The Traditional Janma Kundali arrived in full and was handed to the browser |
| `pdf-download-option-2` | The Essential Janma Patrika, same rule |
| `pdf-download-option-3` | The Comprehensive Janma Patrika, same rule |
| `pdf-download-all-zip` | The ZIP of all three arrived |
| `pdf-download-single-chart` | A single divisional chart PDF arrived |
| `question-asked` | A question was answered in Ask Jyotisha |

## Implementation

One function, `trackEvent` in `backend/jyotisha/web/app.js`, sends every event. The names are held in one table, `EVENTS`, in the same file.

```
window.goatcounter.count({ path: name, title: name, referrer: "", event: true, no_session: true })
```

1. It checks that `window.goatcounter.count` exists before calling it. If the script has not loaded, nothing is sent and nothing fails.
2. The call sits inside a try block, so an analytics error cannot interrupt a chart or a download.
3. `no_session: true` makes every event count. Nothing is deduplicated by visitor, session, address or birth details.
4. The chart event is sent from the success branch of the form submission only. Reloads, reopening a saved chart, settings changes and the sample chart never reach that line.
5. Download events are sent after the whole file has arrived. A failed request never reaches that line.
6. Only the fixed event name is sent. No birth detail, place, chart value, question text or fingerprint.

Page views are sent by a separate function, `track`, with the screen name and without `event`.

## Automated results

Run in Chrome against a recorder that stands in for `window.goatcounter`, with the page served as it is when counting is on.

| Step in one browser session | Chart events expected | Recorded | Test |
|---|---|---|---|
| First successful generation | 1 | 1 | GA 003 |
| Second generation, different details | 2 | 2 | GA 003 |
| First details again | 3 | 3 | GA 003 |
| Invalid generation | 3 | 3 | GA 003 |
| Refresh, which reopens the saved chart | No new event | None | GA 003 |
| Homepage visit and sample chart on the landing page | 0 | 0 | GA 001 |
| Sample chart experience, including a download inside it | 0 | 0 | HOME 003 |
| Moving between tabs | No new event | None | GA 001 |

| Action | Expected | Recorded | Test |
|---|---|---|---|
| Option 1, 2, 3, then option 1 again | Four events, one each, in order | As expected | GA 001 |
| ZIP of all three | `pdf-download-all-zip` once | As expected | GA 003 |
| A PDF request that fails | No event | None | GA 001 |
| A question answered | `question-asked` once | As expected | GA 003 |
| Page views | Sent apart from events, with paths that start with a slash | As expected | GA 003 |
| Payload content | No birth detail in any call | None found | GA 002 |
| Counter absent | Site and downloads work | Works | GA 002 |

## Not verified

Delivery to the real GoatCounter dashboard has not been observed. The dashboard belongs to the owner and the audit environment cannot reach it. Until it is checked there, this requirement is not complete.

To verify after deployment, in one browser on the live site.

1. Generate a chart. Edit the details and generate a second. Enter the first details and generate again.
2. Submit one invalid form. Refresh the chart page.
3. On the Downloads tab press each of the three Download PDF buttons, then the ZIP button.
4. Ask one question.
5. In GoatCounter, open the site `myjanmapatrika` and look under events. Expected. `birth-chart-generated` 3, one each for the three option events, `pdf-download-all-zip` 1, `question-asked` 1.

An ad blocker or a browser privacy setting can stop the GoatCounter script from loading. Events from such visitors are not counted, and the site still works.

A download event records that the file was generated and handed to the browser. It cannot show that the file was saved or opened.
