# Production 502 during birthplace entry. Investigation

Version 0.8.3. Written December 9, 2026 (Pacific time).

## 1. Summary

| Question | Answer | How it is known |
|---|---|---|
| Which request returned 502 | `GET /v1/locations/search`, the place suggestions request | Code trace of the live version, section 2 |
| Was a chart calculation involved | No. `POST /v1/chart` was never sent | The form showed "Please choose the place of birth from the list.", which is printed only when submission is blocked before any request |
| Is there an upstream geocoding provider that could fail | No. Places come from a city list bundled inside the engine. No outside service is called | `backend/jyotisha/geocoding.py` |
| Who produced the 502 | Render's front proxy, not the application. The application has no code path that answers 502 | Search of `api.py`. The status codes it can send are 200, 409, 422, 429 and 503 |
| Why the visitor saw it | The page retried for 20.5 seconds and then printed the raw status. A Render free instance needs longer than that to start | `RETRY_WAIT = [2500, 6000, 12000]` in the live `app.js` |
| Why Render was not ready | Not established. See section 4 | Render logs could not be read from this session |

## 2. Trace of the failing request

The text "The calculation service returned an error (502). Please try again." exists in exactly one place in version 0.8.2, the shared request helper `attempt()` in `backend/jyotisha/web/app.js`. It is reached only when a response is not successful, carries no JSON message from the application, and, for 502, 503 and 504, three retries have also failed.

While a visitor types a place the page sends two kinds of request.

| Request | Trigger | Can it print that text |
|---|---|---|
| `GET /v1/health` | Background readiness check | No. It has its own handler and prints nothing on failure |
| `GET /v1/locations/search?prefix=true&limit=8&q=...` | 220 ms after each pause in typing | Yes. Its failure handler wrote `err.message` in red inside the suggestion list |

The chart request cannot have been the source, because the place was never confirmed and the form stops before sending.

## 3. Root causes in the application

| # | Defect | Effect on the visitor | Fixed in 0.8.3 |
|---|---|---|---|
| 1 | Retry budget of 20.5 seconds, shorter than a cold start on the free plan | A normal wake up surfaced as an error | Yes |
| 2 | The same request was resent blindly three times | Extra load on a starting engine, no knowledge of readiness | Yes |
| 3 | The raw status code and the words "calculation service" were shown for a place search | Alarming and misleading | Yes |
| 4 | The form level message "Please choose the place of birth from the list." was cleared only by the next press of Calculate | It stayed on screen after a valid place was selected, and beside a server failure it read as the visitor's mistake | Yes |
| 5 | A failed search left no way forward except typing again | No recovery path | Yes |

## 4. Render evidence, and what is still unknown

Render logs and events were not available to this investigation. The Render dashboard in the browser session was signed out, and signing in is the owner's action. No log line is quoted here because none was seen.

What was measured on production at 22:57 to 23:05 Pacific on December 9, 2026, with the service awake.

| Check | Result |
|---|---|
| `/v1/health` | 200 in 74 ms, version 0.8.2 |
| Place search "fremont, california" | 200 in 172 ms. Fremont CA first, then Nebraska and Ohio |
| Place search "fremont", "fr", "bengaluru", "chikkaballapura" | 200 in 73 to 109 ms each |

Two explanations fit a proxy 502, ranked by likelihood.

1. **Deployment restart.** Version 0.8.2 went live shortly before the report. On the free plan a new deploy replaces the single instance, and requests in that window get 502 from the proxy.
2. **Cold start after 15 idle minutes.** The proxy answers 502 or holds the request while the instance boots, typically 30 to 60 seconds.

A third cause, the engine running out of memory, was tested and is unlikely. The process uses 43 MB after import and 175 MB after the first place search, against a 512 MB limit.

To settle which of the first two happened, open Render, then the service, then Events and Logs, for December 9 between 22:30 and 23:00 Pacific. A "Deploy live" event in that window confirms cause 1. A "Service waking up" entry confirms cause 2. The fix below covers both.

## 5. Fix

| Area | Change | File |
|---|---|---|
| Readiness | On a 502, 503 or 504 with no application message, or no answer at all, the page polls `/v1/health` with growing pauses of 1.5, 3, 6, 10, 15, 20, 20 and 20 seconds, about 95 seconds in all | `web/app.js`, `untilReady` |
| Resend | The original request is sent again only after health answers, and at most twice. A chart is never submitted in a loop | `web/app.js`, `attempt` |
| Auto continue | Suggestions appear by themselves when the engine is up. A chart calculation carries on by itself. Typed details stay in the form | `web/app.js` |
| Messages | Separate wording for waking, offline, lookup failure, place data failure, invalid input, calculation fault and not available after retries. No status code is shown | `web/app.js` |
| Place data failure | The search endpoint now answers a stated 503 `location_lookup_unavailable`. The reason goes to the server log. The typed text is never logged | `api.py` |
| Stale message | Confirming a place clears every earlier message. Editing the place field clears the form level message | `web/app.js` |
| No needless requests | Opening or filling in the form starts no wake up of its own. The only background check is the silent one from the landing page | `web/app.js` |

Messages now shown.

| Situation | Where | Wording |
|---|---|---|
| Engine waking, place search | Suggestion list | The place search is starting up. After a quiet spell this can take up to a minute. Your typing is kept and the suggestions will appear by themselves. |
| Engine waking, chart | Under the form | Waking the chart engine. After a quiet spell this can take up to a minute. Your details are kept and the page will carry on by itself. |
| Not up after about 95 seconds, place search | Suggestion list, with Try again | The place search did not start in time. Your typing is kept. |
| Not up after about 95 seconds, chart | Form message | The chart engine did not start in time, so nothing was calculated. Your details are kept on this page. Please press Calculate my chart again in a minute. |
| Place data failure | Suggestion list, with Try again | The place search is not available just now. Your typing is kept. |
| No such city | Suggestion list | No city found with that name. Try a nearby larger city, or use Enter coordinates below. |
| Calculation fault | Form message | The chart could not be calculated because of a problem on our side. Your details are kept on this page. Please try again. |
| Offline | Either | You appear to be offline. |

## 6. Tests

All run locally in Chrome through Playwright, with the proxy 502 imitated by answering 502 with an empty body.

| # | Scenario asked for | Test | Result |
|---|---|---|---|
| 1 | Fremont, California, engine awake | `PLACE 001`, four spellings | Pass |
| 2 | Fremont, California, engine sleeping | `ERR 001` | Pass |
| 3 | Bengaluru, India, engine awake | `PLACE 003`, `E2E` journeys | Pass |
| 4 | Bengaluru, India, engine sleeping | `ERR 001` | Pass |
| 5 | Invalid location, typed and not selected | `PLACE 004` | Pass |
| 6 | No suggestions | `PLACE 005` | Pass |
| 7 | Place data unavailable | `ERR 003`, `GEO 006` | Pass |
| 8 | Engine answers 502 on the chart request | `ERR 004` | Pass. Two sends in total, identical bodies |
| 9 | Engine takes longer than the whole wait | `ERR 002`, `ERR 005` | Pass. One send, bounded health checks |
| 10 | Manual coordinates | `PLACE 005` | Pass |
| 11 | Success after a failed first attempt, no reload | `ERR 002`, `ERR 005`, `ERR 006` | Pass |

Full suite result is in `END_TO_END_TEST_REPORT.md`.

## 7. Production verification

| Item | Status |
|---|---|
| Production reachable and place search correct while awake, version 0.8.2 | Verified, section 4 |
| Version 0.8.3 live on production | Verified at 00:04 Pacific on December 10, 2026. `/v1/health` reports 0.8.3 |
| Place search on production, awake, version 0.8.3 | Verified. "fremont, california" answers 200 with Fremont, California, United States first |
| Real cold start timed on production | Observed once. Render's loading page ran from 00:03:41 to after 00:04:07, at least 26 seconds, longer than the old 20.5 second retry budget. This supports the cold start explanation and is not log evidence |
| Form behaviour on production during a cold start | **Not yet observed.** The service was already awake once 0.8.3 could be checked |
| Render log evidence for the original 502 | **Not obtained** |

The fix is live and its awake behaviour is verified on production. Its behaviour through a real cold start is verified locally only.

Version 0.8.4 adds one more guard. If the host ever returns its own loading page in place of an answer, the page treats that as a starting engine and waits, as it does for a 502 (`ERR 007`).

Steps to verify after the push.

1. Confirm `/v1/health` reports version 0.8.3 or later.
2. Leave the site untouched for 20 minutes.
3. Open the site, go straight to the form, type "fremont, california".
4. Expected. The starting up line appears in the list, then the suggestions, with no status code anywhere.
5. Select Fremont, enter a date and a time, press Calculate my chart.
