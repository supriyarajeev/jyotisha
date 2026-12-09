# Architecture

## Principle

Two layers with a hard wall between them. The calculation layer is deterministic code. The interpretation layer may only read what the calculation layer and the rule library hand it.

```mermaid
flowchart TD
    UI[Web interface<br/>static HTML, CSS, JS<br/>served by FastAPI] --> API[FastAPI<br/>jyotisha.api]
    API --> BIRTH[birth.py<br/>birth identity orchestrator]
    BIRTH --> GEO[geocoding.py<br/>offline GeoNames + zone polygons]
    BIRTH --> TIME[timeres.py<br/>IANA historical time zones]
    BIRTH --> EPH[ephemeris/base.py<br/>adapter interface]
    EPH --> SWE[ephemeris/swiss.py<br/>Swiss Ephemeris + JPL based files]
    BIRTH --> ZOD[zodiac.py<br/>Rashi, Nakshatra, Pada<br/>exact rational arithmetic]
    BIRTH --> REC[(CalculationRecord<br/>facts + conventions + fingerprint)]
    REC --> DB[(PostgreSQL<br/>db/schema.sql)]
    REC --> DASHA[dasha.py vargas.py<br/>analysis.py transits.py]
    DASHA --> RULES[rules.py consult.py<br/>deterministic rule engine]
    SRC[(Verified source library)] --> RULES
    RULES --> EVID[Evidence objects]
    EVID --> LLM[Optional LLM phrasing<br/>not built]
    REC --> LLM
    LLM --> VER[Deterministic verifier]
    VER -->|pass| UI
    VER -->|fail| FALLBACK[Insufficient evidence response]
```

## Frontend choice

The interface is plain HTML, CSS and JavaScript in `backend/jyotisha/web`, served by the same FastAPI process. This needs no Node install and no build step, gives one thing to run and one thing to deploy, and avoids cross origin configuration. The files contain no calculation code. A move to Next.js remains possible later because the interface only talks to the `/v1` API.

## Folder structure

```
jyotisha/
  ASTROLOGY_RULES.md  CALCULATION_CONVENTIONS.md  ANTI_HALLUCINATION.md  TESTING.md
  LICENSING.md  README.md
  backend/
    jyotisha/        config, zodiac, timeres, geocoding, birth, api, cli
      ephemeris/     base (interface), swiss (adapter)
    ephe/            Swiss Ephemeris data files, 8 January 1200 to early 2400. Birth years 1201 to 2399 are accepted
    tests/           4 suites plus golden/reference_charts.csv
  db/schema.sql
  docs/              ARCHITECTURE, MASTER_BUILD_PROMPT, openapi.json
```

## API (Phase 2)

| Method | Path | Purpose |
|---|---|---|
| GET | `/v1/health` | Liveness and version |
| GET | `/v1/conventions` | Default conventions and allowed options |
| GET | `/v1/locations/search?q=&country=` | Candidate places. Always needs user confirmation |
| POST | `/v1/birth-identity` | Calculation record only |
| POST | `/v1/chart` | Record, chart facts, 13 divisional charts, Dasha tree, running period, fired rules, transits |
| POST | `/v1/ask` | Answer to a question, built from the chart. Takes `question`, `depth`, `context_topic` |
| POST | `/v1/learn` | 11 lessons built from the chart |
| GET | `/v1/topics` | Life areas and depth options |

Error codes for `/v1/birth-identity`. 409 repeated local hour (response lists both options). 422 nonexistent time, unknown zone or invalid input. 503 ephemeris data unavailable. The complete machine readable contract is `docs/openapi.json`.

## Privacy

Geocoding and time zone lookup run offline. Birth data leaves the server only when a later phase sends a calculation record to an LLM provider, and that path will send no name or contact detail.
