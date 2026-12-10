# Free hosting performance, assessment and plan

Version 0.7.0. Nothing in this document moves production. Section 3 is a proposal that waits for the owner's approval.

## 1. Existing architecture

| Question | Finding |
|---|---|
| Frontend and backend | Deployed together. One Render Free web service, built from `backend/Dockerfile`, runs FastAPI |
| Rendering | No server side rendering and no build step. `index.html`, `app.js`, `styles.css` and two font files are plain static files served by FastAPI |
| Database | None. Nothing is stored |
| What makes the first visit slow | Render stops a free web service after about 15 minutes without traffic. The next request waits while the container starts. Because the same service serves the page files, the visitor sees a blank tab for that whole wait |
| Is Python the cause | No. See the measurements below. The application imports in half a second |

## 2. Measurements

Taken on the development machine on 9 December 2026. They are not measurements of the deployed site.

| Metric | Result |
|---|---|
| Python process start to application imported | 0.5 s |
| PDF library loaded at startup | No. It loads on the first PDF request |
| Health check, first and then median of 20 | 40 ms, then 2.6 ms |
| Chart, first and then median of 10 | 223 ms, then 27 ms |
| Kundali PDF, first and warm | 90 ms, 22 ms |
| Essential PDF, first and warm | 33 ms, 31 ms |
| Comprehensive PDF, 20 pages | 310 to 320 ms |
| ZIP of all three | 320 ms |
| Page files | `app.js` 106 KB, `styles.css` 34 KB, `index.html` 3 KB, fonts 51 KB and 42 KB. Text is compressed in transit |
| Chart requests while moving between tabs | 0, test WAKE 002 |
| Chart requests on a double press of Calculate | 1, test WAKE 002 |

Not measured. Cold start time on Render, warm response times on Render, load time on a mobile network. These need the deployed site and a clock, and the audit environment cannot reach it. Render's own notice says a free instance can delay requests by 50 seconds or more.

## 3. Proposed free architecture

| Part | Today | Proposed | Plan |
|---|---|---|---|
| Page files | Served by the web service | Render Static Site on Render's CDN | Free |
| API and Swiss Ephemeris | Render web service | The same service, unchanged, API only | Free |

Effect. The landing page, form and navigation would appear at once from the CDN at any hour. Only the first calculation after a quiet spell would wait for the engine, with the wake up notice already built in this version.

Work needed, none of it done yet.

1. `app.js` calls the API by relative path. Add one setting for the API address.
2. Allow the static site's origin on the API with CORS, for that one origin only.
3. Move the security headers for the page files into the static site's header rules in `render.yaml`. Add the API address to `connect-src`.
4. The visit counter is switched on by the server today. On a static site it becomes a fixed tag in `index.html`.
5. A second service in `render.yaml`, with the current site kept running until the new one passes the browser suite.
6. Decide the public address. The static site would get a new `onrender.com` name unless the current name is moved to it.

Rollback. Delete the static site. The current service keeps serving the pages throughout, so nothing is lost.

Risk. Two origins make cookies irrelevant here, since none are used, and make the privacy statement unchanged. The API would be callable from one more origin.

## 4. Done in this version, safe on the current single service

| Change | Detail | Evidence |
|---|---|---|
| Background wake up | The landing page sends one light health request without blocking. Tries are spaced 2, 4, 8, 15, 30 and 30 seconds and then stop | WAKE 001 |
| Readiness on the form | Opening the birth form checks again. If the engine is not ready after 2.5 seconds a notice reads "Preparing your birth chart engine. This may take a little longer on the first visit." It clears by itself | WAKE 001 |
| No duplicate checks | One health request at a time | WAKE 001 |
| One calculation per action | The button is disabled while a request runs | WAKE 002 |
| No recalculation on navigation | Tabs read the chart already in memory | WAKE 002 |
| Browser caching | Page files revalidate on every visit and return 304 when unchanged. Fonts are cached for a year | REL 001 |
| Health check | Returns a fixed status. It calculates nothing and is not counted by analytics | `test_web_interface.py`, GA 001 |
| PDF library | Loaded on first use only | Section 2 |

Honest limit. While pages and API share one free service, the wake up request cannot help a visitor whose very first request is the page itself. It helps when the page is already open, and it is the piece the static site split needs.

## 5. Not changed, with reasons

| Suggestion | Decision |
|---|---|
| Lazy loading of tabs | Not needed. There is one 106 KB script, about 25 KB compressed, and tabs are drawn on demand |
| Lazy start of Swiss Ephemeris | Not needed. Startup is 0.5 s and the first chart 223 ms |
| Reuse chart data for PDFs | Not done. Each PDF recalculates in about 27 ms. Recalculating is what guarantees that a report cannot be stale, and no birth data is kept on the server between requests |
| Keep alive pings from an outside service | Not done. It would need a third party and works against the free plan's terms of fair use |

## 6. Hosting plans

Every service stays on a free plan. No paid service is proposed.
