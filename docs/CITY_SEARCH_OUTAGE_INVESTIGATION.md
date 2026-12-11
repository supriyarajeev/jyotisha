# P0. City search stuck for more than two minutes. Investigation

Version 0.12.3. Investigated on December 10, 2026, 16:57 to 17:05 Pacific (December 11, 00:57 to 01:05 UTC).

## 1. Root cause

There are two separate faults. The first caused the missing suggestions. The second turned it into an endless wait.

### 1.1 The whole service is down on the host

Measured from a browser against the live site, at 00:57 UTC and again at 01:04 UTC.

| Address | Answer | Time | Header `x-render-routing` |
|---|---|---|---|
| Home page | 502, the host's own error page | 163 to 192 ms | `no-deploy` |
| `/v1/health` | 502, same page | 83 to 256 ms | `no-deploy` |
| `/v1/locations/search` for bangalore and davangere | 502, same page | 83 to 233 ms | `no-deploy` |
| Stylesheet | 502, same page | 170 ms | `no-deploy` |

Every address fails, in a fraction of a second, with the host saying the service is "currently unavailable". This is not a cold start. A sleeping free service holds the request and answers after it wakes. Here the host answers at once that it has no running copy of the service to send the request to. Nothing has reached the application, so the city search code, the place data and the time zone lookup were never run.

The reader who reported the bug had the page open from before the service went down, which is why the form was on screen while nothing behind it answered.

**Update, same evening.** The owner received an alert from the host. "An instance of your Web Service my-janma-patrika exceeded its memory limit, which triggered an automatic restart." So the host stopped the service for using more than its 512 MB. The memory work is in `MEMORY_INVESTIGATION.md`. The paragraph below was written before that alert was known.

**Why the host has no running copy is not established.** That is shown only in the Render dashboard (Events and Logs), which needs the owner's sign in. I opened the dashboard and it asked for a password, so I stopped there. The likely candidates, none confirmed, are a deploy that failed or is still in progress after a push, a monthly limit of the free plan being reached, or the service being suspended.

### 1.2 What was ruled out

| Suspect | Finding |
|---|---|
| Geocoding provider, API key, rate limit | There is none. Place search is an offline list packaged with the application. No outside request is made |
| The code of the last three releases failing to start | Versions 0.12.0, 0.12.1 and 0.12.2 were each unpacked from the committed files alone, installed into a fresh environment with today's newest library versions on the production Python (3.13), and started with the production command. All three started, and health and search answered 200 |
| A library release breaking a fresh build | Same test. fastapi 0.167.0, starlette 1.10.0, uvicorn 0.56.0, pydantic 2.14.4, reportlab 5.1.3 all work |
| Memory | 194 MB after a chart and a Comprehensive report. The free plan allows 512 MB |
| The searches themselves | bangalore gives Bangalore, Karnataka, India in 1.0 s on the first search (the place list loads then) and davangere and fremont in 12 ms after that |

A real Docker build could not be run in the workspace (no Docker service), so the image build itself is not verified here. The Dockerfile did not change in these releases.

### 1.3 The page could wait without limit

This is the fault in the application, and it is why the reader saw "starting up" for more than two minutes with no way forward.

1. **No request had a time limit.** Neither the search request nor the readiness check could be abandoned. While the host held a connection open without answering, as it can during a restart, the page waited as long as the host did.
2. **The page treated every 502 as a waking engine.** It then checked readiness for up to 95 seconds before saying anything had failed, even when the host had already said there was nothing to wake.
3. **Each waiting search ran its own readiness checks.** Typing slowly started several searches, and each one polled the health address separately. Old searches kept polling after newer text had replaced them.
4. **The readiness check accepted the host's loading page.** Any answer with status 200 counted as ready, including a page that was not the application's own reply.

## 2. Code changes

All in `backend/jyotisha/web/app.js`.

| Change | Effect |
|---|---|
| `timedFetch` | Every request is abandoned after a limit. 8 s for a readiness check, 15 s for a city search, 70 s for a calculation |
| `untilReady` has a total budget of 75 s | The longest possible wait for a starting engine is bounded, whatever the host does |
| `untilReady` is shared | One readiness check runs however many requests are waiting |
| `hostDown` | When the host reports no running service twice in a row, the page stops after about 2 seconds and says the search is temporarily unavailable, with Try again |
| Readiness needs the application's own reply | The host's loading page no longer counts as ready |
| `alive` check | A search replaced by newer text stops. It is not sent again and does not poll |
| Watchdog in the place field | If nothing has resolved after the budget plus two request limits, the loading line is cleared and the retry is shown |
| Explicit states | "Getting the city search ready" while the engine starts, "Searching for cities" while a search runs, suggestions, "No city found", "temporarily unavailable" or "did not start in time" with Try again |
| Warm up | The engine was already woken when the landing page loads. It is now also woken when the form opens |
| Calculation | The same fast answer when the host has no running service |

The typed city is kept in every case. The first search is still carried through by itself once the engine answers. A place can still be confirmed only by choosing a suggestion.

## 3. Test results

Complete suite. Run in the development workspace, where the service works.

| ID | Case from the brief | Result |
|---|---|---|
| ERR 001 | First search after inactivity, and search during startup. The search is kept and completes by itself | Pass, fremont and bengaluru |
| ERR 008 | Host accepts the connection and never answers. Ends in "did not start in time" with Try again in under 8 s with shortened limits. Loading line cleared. Checks stop. Retry works without retyping and gives the Karnataka city with Asia/Kolkata | Pass, bangalore and davangere |
| ERR 009 | Host has no running service, replayed exactly as measured above. "Temporarily unavailable" in under 6 s with the normal limits. One search request and two readiness checks | Pass |
| ERR 010 | Five searches typed slowly into a sleeping engine. One chain of readiness checks. Only the newest text is sent again and shown | Pass |
| ERR 011 | Slow but working search. "Searching for cities" then the cities, with coordinates and time zone kept on selection | Pass |
| ERR 002 | Engine never wakes. Retry without reload | Pass |
| ERR 003 | The search reports its own failure | Pass |
| PLACE 005 | No matching city | Pass |
| PLACE 007 | City changed while a request is pending. The late answer cannot replace the newer choice | Pass |
| FORM 004 | Coordinates and time zone of the chosen place reach the calculation | Pass |

## 4. What is not fixed and not verified

1. **The outage itself.** The site was still down at 01:04 UTC. Nothing in this release can bring it back. It needs the owner to look at the Render dashboard.
2. **The cause of the outage.** Not known, as stated in 1.1.
3. **A first visit while the service is down.** The page cannot load at all then, so no message from the application can be shown. Only the host's error page appears.
4. **Production behaviour of this fix.** Not observed, because production is down and this version is not deployed.
5. **How long the host holds a request during a restart.** Not measured. The limits above bound the wait whatever that time is.
