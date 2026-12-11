# P0. Memory on the free instance. Investigation, changes and measurements

Version 0.12.4. Measured on December 10, 2026 in the development workspace, on the production Python (3.13) with the production start command. The free instance allows 512 MB.

## 1. Root cause

**What is established.** The host's alert says the instance exceeded its memory limit and was restarted. During the restart every address answered 502, which is the outage recorded in `CITY_SEARCH_OUTAGE_INVESTIGATION.md`.

**What the measurements show.** Three things in the application made that possible.

| # | Finding | Measured |
|---|---|---|
| 1 | The city list cost 134 MB the first time anyone searched for a city, and kept it | 51 MB at startup, 185 MB after the first search |
| 2 | The server worked on up to 40 requests at the same moment. Each Comprehensive report being built at once added about 11 MB | 16 at once 379 MB. 40 at once 636 MB, which is over the limit |
| 3 | Memory used during a burst was never handed back | 654 MB still held while idle afterwards |

So a warm instance sat at about 200 MB, and overlapping report requests could carry it past 512 MB and keep it there.

**What is not established.** I have not seen the host's memory graph or logs, because the dashboard needs the owner's sign in. Two questions stay open.

1. Which requests were in flight when the limit was passed. One visitor alone did not reach 512 MB in any test here. About 28 heavy requests at once are needed at 11 MB each. Slow processing on a shared processor makes overlap more likely, because requests queue up and pages retry.
2. Whether the host started more than one worker. The start command did not state a worker count, and the server takes its count from the `WEB_CONCURRENCY` setting when a host provides one. Each extra worker is a second full copy, about 200 MB when warm, so three workers alone would pass the limit. I could not check what the host sets. The count is now fixed at one in the start command, and the new startup log line prints the setting, so the next deploy will show it.

There is no AI model in the application, so no model context is held in memory.

## 2. Memory by operation

One server process, one request at a time unless stated. Megabytes held by the process after each step.

| Step | Before (0.12.3) | After (0.12.4) |
|---|---|---|
| Startup, health answered | 51 | 51 |
| First city search | 185 | 96 |
| First chart, all 13 divisional charts | 193 | 113 |
| Life areas overview, one life area, Ask Jyotisha full reading | 193 | 113 |
| Kundali PDF | 194 | 121 |
| Essential PDF | 194 | 122 |
| Comprehensive PDF | 195 | 130 |
| 25 more charts, different births | 196 | 130 |
| 16 more Comprehensive PDFs, one after another | 197 | 136 |
| Chart from coordinates alone (time zone data loads) | +17 | +18 |
| 4 Comprehensive PDFs at the same moment | 231 | 146 (peak 149) |
| 8 at the same moment | 279 | 149 (peak 151) |
| 16 at the same moment | 379 | 150 (peak 152) |
| 40 at the same moment | 636 | 153 (peak 157) |
| 40 again | 653 | 152 (peak 158) |
| 12 ZIPs of all reports at the same moment | 654 | 153 (peak 159) |
| Idle afterwards | 654 | 153 |

Sixty complete visits in a row after the change (chart, areas, one area, a question, all three PDFs, a different birth each time) held 133, 134, 135, 134, 137, 135 MB at every tenth visit. That is 2 MB of drift in 50 visits, with no steady climb.

Calculation, interpretation and Ask Jyotisha are small. A chart is about 8 to 17 MB the first time and nothing measurable after that. The spikes come from report building and only when several run at once.

## 3. Workers and concurrency

| Setting | Before | After |
|---|---|---|
| Worker processes | not stated. Taken from `WEB_CONCURRENCY` if the host sets it | `--workers 1`, stated in the start command |
| Requests worked on at once | 40, the server's default | 6 (`JYOTISHA_THREADS`). The rest wait in line and hold almost no memory |
| Reports built at once | 40 | 2 (`JYOTISHA_PDF_SLOTS`). A request that waits more than 45 s is told the service is busy and to try again |
| Allocator pools | one for each thread | 2 (`MALLOC_ARENA_MAX=2`) |
| Memory after a report | kept | handed back (`malloc_trim`) |

On a fraction of a processor, building two reports at a time is not slower than building forty. Forty simultaneous Comprehensive reports finished in 52 s before and 44 s after, all with status 200.

## 4. Code changes

| File | Change |
|---|---|
| `tools/build_places.py`, `jyotisha/data_places.tsv.gz` (3.8 MB), `data_places.json` | The city list is prepared once into a compact file. Same 34,006 cities and the same alternate spellings |
| `jyotisha/geocoding.py` | Reads that file line by line. Each city keeps its other spellings as two strings in place of about ten objects. `Place` uses slots. 134 MB became 45 MB, and the first search went from 1.0 s to 0.5 s |
| `requirements.txt` | geonamescache moved to the test and tool section. The running service no longer installs or loads it |
| `jyotisha/memory.py` | Memory reading, structured log lines, the report slots and the hand back of freed memory |
| `jyotisha/api.py` | Startup step sets 6 working threads. Report building runs inside a slot. Busy answer with status 429 and Retry-After. Log line at the end of each request |
| `jyotisha/interpret.py` | Log line at the start and end of interpretation |
| `Dockerfile` | `--workers 1` and `MALLOC_ARENA_MAX=2` |

Nothing was removed. No calculation, interpretation or report changed. The complete suite, which compares positions, divisional charts, periods and report text, passes unchanged.

Not changed, because the measurements did not justify it. Reference data was already loaded only when first needed. Nothing caches charts between requests except the one sample chart for the landing page. No temporary files are written, and reports are built in memory and released.

## 5. Diagnostics added

One line of JSON on standard output per stage, which appears in the host's log view.

```
{"event":"startup","rss_mb":51,"version":"0.12.4","threads":6,"pdf_slots":2,"workers":"unset"}
{"event":"chart_start","rss_mb":95}
{"event":"chart_end","rss_mb":111,"ms":166,"rss_before_mb":95}
{"event":"interpretation_start","rss_mb":112,"version":"8"}
{"event":"interpretation_end","rss_mb":112,"version":"8","ms":11}
{"event":"pdf_start","rss_mb":113,"kind":"comprehensive"}
{"event":"pdf_end","rss_mb":130,"kind":"comprehensive","ms":1180,"rss_before_mb":113}
{"event":"request_done","rss_mb":130,"route":"/v1/report.pdf","status":200,"ms":1392}
```

Only these fields are ever written. event, rss_mb, ms, rss_before_mb, route, status, kind, version, threads, pdf_slots, workers. No date, time, place, coordinates, question or visitor address. City searches are not logged at all. Test MEM 004 holds this. Set `JYOTISHA_MEMORY_LOG=0` to turn the lines off.

## 6. Tests

| ID | What it proves |
|---|---|
| MEM 001 | The compact city file holds exactly the cities, coordinates, time zones and alternate spellings of the package it was built from |
| MEM 002 | One worker and the allocator setting are in the Dockerfile. The running server allows 6 requests at a time |
| MEM 003 | Six report requests at once are all served and never more than two are built together. With both slots held, a request gets status 429 with Retry-After, and slots are given back |
| MEM 004 | Every stage logs. Only the allowed fields appear. Nine private values, including the birth year, the coordinates, the place and the question, appear nowhere in the log |
| MEM 005 | A real server process. Under 90 MB at start, the city list under 80 MB, under 220 MB warm, under 260 MB after 12 simultaneous Comprehensive reports and after 10 more visits, with under 15 MB of growth |

## 7. Is the free instance enough

Yes, on these measurements. A warm instance holds about 135 MB and the worst burst tested reached 159 MB, against a limit of 512 MB. That is roughly 350 MB of headroom.

Three cautions.

1. These figures are from the workspace and not from the host. The host may count memory somewhat differently. The new log lines will show the real figures after the next deploy. Look for `rss_mb` in the log view.
2. If `workers` in the startup line shows a number above 1, tell me. The start command now overrides it, but it would confirm the cause.
3. The free plan still sleeps after 15 minutes without visitors and has a fraction of a processor, so a Comprehensive report can take many seconds. That is a speed limit and not a memory limit.

No upgrade is recommended. If the host's own figures later show the service near the limit despite this, note that the first paid size does not add memory. On Render's pricing page, read on December 10, 2026, the 0.5 CPU plan (formerly Starter) is 7 dollars a month with the same 512 MB, and the 1 CPU plan (formerly Standard) is 25 dollars a month with 2 GB. The 7 dollar plan would remove the sleep after 15 idle minutes and give five times the processor share, which shortens the overlap of slow requests, but only the 25 dollar plan raises the memory limit.
