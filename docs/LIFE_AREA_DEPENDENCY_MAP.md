# Life area dependency map

Every place the sixteen areas are defined, calculated, shown or exported, as found in the code.

| Where | What it holds | Reads the canonical list |
|---|---|---|
| `taxonomy.py` `LIFE_AREAS` | Id, engine key, label, definition, houses, supporting houses, significators, divisional chart, order | It is the list |
| `consult.py` `AREAS` | Built in a loop from `taxonomy.LIFE_AREAS`, adding question words from `AREA_WORDS` | Yes |
| `consult.py` `MEANING` | Four sentences for each engine key, one for each assessment level | Keyed by engine key. Checked equal to `AREAS` by a test |
| `consult.area_reading` | Factors for and against, category, timing, relevant planets | Yes, through `AREAS` |
| `consult._area_answer`, `_overview_answer`, `areas_summary`, `_timing_answer` | Readings, the full reading, the overview rows, the integrative area | Yes |
| `consult.ask` | Routes a question to an area by `words`, to timing by `TIMING_WORDS`, and resolves a context id with `taxonomy.resolve` | Yes |
| `guide.AREA_GUIDE`, `guide._example` | Everyday meaning, why the houses matter, one illustration for each engine key | Keyed by engine key. Labels and definitions are not repeated there |
| `api.py` `/v1/areas`, `/v1/area`, `/v1/topics` | Rows, one reading, the list | Yes |
| `report.build_pdf` | Area sections of the Comprehensive report, in engine order, then the timing area | Yes |
| `web/app.js` `areaGrid`, `openArea`, `tabAreas` | Cards and readings. Labels arrive from `/v1/areas`. No label is written in the script | Yes |
| `insight.planet_profile` | "Areas of life it bears on" chips, by engine key | Yes, through `AREAS` |

Test TAX 001 fails if a canonical label appears in any file other than `taxonomy.py`.

Not present in the application. Database tables, saved interpretations, caches and model prompts. There is nothing of that kind to migrate or invalidate.
