# Master implementation audit, version 0.8.0

Audited before any change in this round. Paths are relative to `backend/jyotisha/` unless stated.

## 1. Deployment

| Item | Finding |
|---|---|
| Deployed repository | `github.com/supriyarajeev/my-janma-patrika`, branch `main`. The address `supriyarajeev/jyotisha` is an older name that GitHub forwards to it. They are one repository |
| Hosting | One Render Free web service defined in `render.yaml`, built from `backend/Dockerfile`. A push to `main` deploys |
| Frontend | Plain files in `web/`. `index.html`, `app.js`, `styles.css`, two fonts. No framework, no build step, no routes on the server. Views are drawn by `app.js` |
| Backend | FastAPI in `api.py` |
| Database, stored charts, interpretation caches | None exist. Nothing is stored on the server. The browser keeps the birth form under one key, `jyotisha.profile.v1` |
| Language model | None. "Ask Jyotisha" is `consult.ask`, a keyword router over fixed rules. There are no prompts and no context assembly for a model |

## 2. Modules

| Concern | File and entry point |
|---|---|
| Time zone and UTC | `timeres.py` |
| Positions, Lagna, Nakshatra, Pada | `birth.calculate_birth_identity`, Swiss Ephemeris through `ephemeris/` |
| Houses, lordship, dignity, aspects, conjunctions, exchanges, combustion | `analysis.py` |
| Divisional charts | `vargas.varga_sign`, one explicit rule for each of 13 charts |
| Vimshottari Dasha | `dasha.py`, three levels, year of 365.25 days |
| Yoga and placement rules | `rules.RULES`, 15 rules, evaluated by `rules.evaluate` |
| Life area readings | `consult.area_reading`, `consult._area_answer`, `consult._overview_answer` |
| Question routing | `consult.ask` |
| Plain language, glossary, yoga audit | `guide.py` |
| Planet profiles, period explanations, time sensitivity | `insight.py` |
| PDFs | `report.build_kundali`, `report.build_pdf`, guarded by `report.verify_export` |
| Bundle shared by every screen and PDF | `chart.build_bundle` |
| Analytics | `trackEvent` in `web/app.js`, switched on by `JYOTISHA_GOATCOUNTER_CODE` |
| Tests | `backend/tests/`, 15 files |

## 3. Migration risks found

| Risk | Handling |
|---|---|
| The engine keyed areas by short names such as `career`. Tests, links from planet profiles and follow up questions use them | Short names kept as engine keys. Canonical ids added and accepted everywhere on input |
| "Advanced studies" was its own area and is merged in the new list | The name `higher_education` is an alias of `education_knowledge` |
| Rating words appeared in sentences and tests | Labels replaced in one dictionary. Sentences reworded where the old word was used as an adjective |
| No stored data | No data migration is needed and none was written. Section 14 of the brief is recorded as not applicable |
