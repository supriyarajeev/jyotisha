# Render architecture audit

Version 0.8.1. Audit only. Nothing in production was changed for it.

## Current architecture

| Question | Finding | Evidence |
|---|---|---|
| Repository serving production | `supriyarajeev/my-janma-patrika`, branch `main`. `supriyarajeev/jyotisha` is an older name that forwards to it | Render dashboard shown by the owner, and `git ls-remote` |
| Services | One. A Render Free web service named `my-janma-patrika`, Docker runtime, managed by `render.yaml` | `render.yaml`, dashboard |
| Frontend and backend | In the same service. FastAPI serves the page files | `api.py`, routes `/` and `/static` |
| Frontend framework | None. No Next.js, no React, no build step, no server side rendering. Three text files and two fonts in `backend/jyotisha/web/` | Repository |
| Routing | One page. Views are drawn by `app.js` and the address stays `/`. There are no deep links to break on refresh | `app.js` |
| FastAPI entry point | `jyotisha.api:app` | `backend/Dockerfile` |
| API routes | `/v1/health`, `/v1/conventions`, `/v1/topics`, `/v1/sample`, `/v1/locations/search`, `/v1/birth-identity`, `/v1/chart`, `/v1/area`, `/v1/areas`, `/v1/period`, `/v1/ask`, `/v1/learn`, `/v1/report.pdf`, `/v1/reports.zip` | `api.py`, `docs/openapi.json` |
| API base address in the page | Relative paths. No setting exists | `app.js` |
| CORS | None configured. Cross origin requests are refused, and a test asserts it | `test_privacy.py` |
| Environment variables | `JYOTISHA_GOATCOUNTER_CODE`, `JYOTISHA_RATE_LIMIT_PER_MIN`. No secrets | `api.py`, `render.yaml` |
| PDF generation | Built in memory for each request and returned. No file is written | `report.py`, `test_privacy.py` |
| Authentication, database, sessions | None | Repository |
| Local memory | A rate limiter and a one day cache of transit scans. Both rebuild after a restart | `api.py`, `transits.py` |
| Sample chart | Fetched from `/v1/sample` when the landing page opens. It needs a live backend today | `app.js`, `api.py` |
| Security headers | Set by FastAPI middleware on every response, including the page files | `api.py` |
| Visit counter | The server adds the GoatCounter tag to `index.html` when the variable is set | `api.render_index` |

## What causes the wait

Render stops a free web service after about 15 minutes without requests and shows its own waiting screen while it starts. The page files are served by that same service, so a first visitor waits before seeing anything. The application itself starts in about half a second. The wait is the platform starting the container.

## Compatibility with a static site

| Feature | Compatible | Note |
|---|---|---|
| Page files | Yes | Already static |
| Routing | Yes | One page, no rewrite rule needed |
| Sample chart | Needs a change | Must be shipped as a data file produced by the engine |
| API calls | Needs a change | Need an absolute API address and CORS on the API |
| PDF downloads | Yes, with one header | The page reads `X-Report-Pages` and `X-Report-Fingerprint`, which must be exposed across origins. The file name is set in the page, so `Content-Disposition` is not relied on |
| Security headers | Needs a change | Must be declared for the static site in `render.yaml` |
| Visit counter | Needs a change | The tag must be written into the static `index.html` at build time |
| Privacy statement | Unchanged | Birth details still go only to the project's own API |
