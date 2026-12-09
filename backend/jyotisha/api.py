"""HTTP API for Phase 2. Run with  uvicorn jyotisha.api:app --reload  from the backend folder."""
from __future__ import annotations

from datetime import date, time
from functools import lru_cache
from typing import Optional

from pathlib import Path

import os
import re
import time as _time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .birth import BirthInput, calculate_birth_identity
from .chart import build_bundle
from .consult import AREAS, ask
from .learn import lessons
from .config import AYANAMSHAS, NODE_TYPES, CalculationConfig
from .ephemeris import EphemerisError
from .geocoding import OfflineGazetteer
from .timeres import AmbiguousLocalTime, TimeResolutionError
from .zodiac import RASHIS

app = FastAPI(
    title="My Janma Patrika Calculation API",
    version=__version__,
    description="Deterministic South Indian Parashari birth calculations. No interpretation.",
)
# Chart responses are about 100 KB of text. Compression cuts that by roughly nine tenths on slow connections.
app.add_middleware(GZipMiddleware, minimum_size=1024)


# Public deployment guards ------------------------------------------------------
# Rate limit per client address. Heavy endpoints compute a full chart on every call.
RATE_LIMIT_PER_MIN = int(os.environ.get("JYOTISHA_RATE_LIMIT_PER_MIN", "40"))
LIGHT_LIMIT_PER_MIN = RATE_LIMIT_PER_MIN * 6
_HEAVY = ("/v1/chart", "/v1/ask", "/v1/learn", "/v1/birth-identity", "/v1/report.pdf")
_hits: dict = defaultdict(deque)

# Optional visit counting with GoatCounter. Off unless JYOTISHA_GOATCOUNTER_CODE is set to the site code,
# the first part of  CODE.goatcounter.com.  Only fixed page and event names are ever sent, never birth details.
def analytics_code(raw: Optional[str]) -> Optional[str]:
    code = (raw or "").strip().lower()
    return code if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", code) else None


def build_security_headers(code: Optional[str]) -> dict:
    script, img, connect = "script-src 'self'", "img-src 'self' data:", "connect-src 'self'"
    if code:
        host = f"https://{code}.goatcounter.com"
        script, img, connect = f"{script} https://gc.zgo.at", f"{img} {host}", f"{connect} {host}"
    return {
        "Content-Security-Policy": f"default-src 'self'; {img}; style-src 'self' 'unsafe-inline'; {script}; "
                                   f"{connect}; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    }


def render_index(html: str, code: Optional[str]) -> str:
    if not code:
        return html
    tag = (f'<meta name="visit-counter" content="goatcounter">\n'
           f'<script data-goatcounter="https://{code}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n')
    return html.replace("</head>", tag + "</head>", 1)


GOATCOUNTER_CODE = analytics_code(os.environ.get("JYOTISHA_GOATCOUNTER_CODE"))
SECURITY_HEADERS = build_security_headers(GOATCOUNTER_CODE)


def _allow(key: str, limit: int, now: float) -> bool:
    q = _hits[key]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    if len(_hits) > 20000:                       # bound memory under a flood of addresses
        for k in [k for k, v in _hits.items() if not v or now - v[-1] > 60.0][:10000]:
            _hits.pop(k, None)
    return True


@app.middleware("http")
async def guards(request: Request, call_next):
    path = request.url.path
    if path.startswith("/v1/") and path != "/v1/health":
        client = request.client.host if request.client else "unknown"
        heavy = path in _HEAVY
        if not _allow(f"{client}|{'h' if heavy else 'l'}", RATE_LIMIT_PER_MIN if heavy else LIGHT_LIMIT_PER_MIN, _time.monotonic()):
            return JSONResponse({"detail": {"error": "rate_limited", "message": "Too many requests. Please wait a minute and try again."}},
                                status_code=429, headers={"Retry-After": "60", **SECURITY_HEADERS})
    response = await call_next(request)
    for k, v in SECURITY_HEADERS.items():
        response.headers.setdefault(k, v)
    if path.startswith("/v1/"):
        response.headers["Cache-Control"] = "no-store"        # chart data is personal. Never cache it
    return response


@lru_cache(maxsize=1)
def _gazetteer() -> OfflineGazetteer:
    return OfflineGazetteer()


class ConfigIn(BaseModel):
    ayanamsha: str = Field("lahiri", description=f"One of {AYANAMSHAS}")
    node_type: str = Field("mean", description=f"One of {NODE_TYPES}")


class BirthIdentityRequest(BaseModel):
    birth_date: date
    birth_time: time
    latitude: float = Field(..., gt=-90, lt=90)
    longitude: float = Field(..., ge=-180, le=180)
    place_name: str = Field("", max_length=120)
    timezone_id: Optional[str] = None
    fold: Optional[int] = Field(None, ge=0, le=1)
    config: ConfigIn = ConfigIn()


@app.get("/v1/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/v1/conventions")
def conventions() -> dict:
    return {
        "defaults": CalculationConfig().to_dict(),
        "ayanamshas": AYANAMSHAS,
        "node_types": NODE_TYPES,
        "rashis": [{"number": i + 1, "name": r[0], "english": r[1], "lord": r[2]} for i, r in enumerate(RASHIS)],
    }


@app.get("/v1/locations/search")
def search_locations(q: str, country: Optional[str] = None, limit: int = 10,
                     prefix: bool = False) -> dict:
    if len(q) > 80:
        raise HTTPException(422, {"error": "invalid_input", "message": "Place name is too long"})
    results = _gazetteer().search(q, country, max(1, min(limit, 25)), prefix=prefix)
    return {
        "query": q,
        "count": len(results),
        "requires_confirmation": True,
        "candidates": [p.to_dict() for p in results],
    }


MIN_YEAR, MAX_YEAR = 1201, 2399          # whole years covered by the bundled Swiss Ephemeris data files


def _check_request(req: "BirthIdentityRequest") -> None:
    """Reject what cannot be a real birth before any calculation runs."""
    if not (MIN_YEAR <= req.birth_date.year <= MAX_YEAR):
        raise HTTPException(422, {"error": "date_out_of_range",
                                  "message": f"Dates from the year {MIN_YEAR} to {MAX_YEAR} are supported. Please check the year of birth."})
    # A generous first check. Any place on Earth is at most 14 hours ahead of UTC.
    if req.birth_date > (datetime.now(timezone.utc) + timedelta(hours=14)).date():
        raise HTTPException(422, {"error": "future_date",
                                  "message": "The date of birth is in the future. Please check the date."})


def _check_not_future(utc_iso: str) -> None:
    if datetime.fromisoformat(utc_iso) > datetime.now(timezone.utc):
        raise HTTPException(422, {"error": "future_date",
                                  "message": "The date and time of birth are in the future. Please check them."})


def _guarded(fn):
    """Run a calculation and turn engine errors into clear responses. No file path or stack detail leaves the server."""
    try:
        return fn()
    except AmbiguousLocalTime as exc:
        raise HTTPException(409, {"error": "ambiguous_local_time", "message": str(exc), "options": exc.options})
    except TimeResolutionError as exc:
        raise HTTPException(422, {"error": "time_resolution", "message": str(exc)})
    except EphemerisError:
        raise HTTPException(503, {"error": "ephemeris",
                                  "message": "The calculation engine could not compute this chart. Please try again in a moment."})
    except ValueError as exc:
        raise HTTPException(422, {"error": "invalid_input", "message": str(exc)})


@app.post("/v1/birth-identity")
def birth_identity(req: BirthIdentityRequest) -> dict:
    _check_request(req)
    config_args = dict(ayanamsha=req.config.ayanamsha, node_type=req.config.node_type)
    record = _guarded(lambda: calculate_birth_identity(
        BirthInput(req.birth_date, req.birth_time, req.latitude, req.longitude,
                   req.place_name, req.timezone_id, req.fold),
        CalculationConfig(**config_args),
    )).to_dict()
    _check_not_future(record["resolved_time"]["utc"])
    return record



class AskRequest(BirthIdentityRequest):
    question: str = Field(..., min_length=1, max_length=400)
    depth: str = Field("detailed", pattern="^(simple|detailed|expert|teach|technical)$",
                       description="simple, detailed, expert or teach")
    context_topic: Optional[str] = Field(None, max_length=40)


def _bundle(req: BirthIdentityRequest) -> dict:
    _check_request(req)
    bundle = _guarded(lambda: build_bundle(
        BirthInput(req.birth_date, req.birth_time, req.latitude, req.longitude,
                   req.place_name, req.timezone_id, req.fold),
        CalculationConfig(ayanamsha=req.config.ayanamsha, node_type=req.config.node_type),
    ))
    _check_not_future(bundle["record"]["resolved_time"]["utc"])
    return bundle


@app.post("/v1/chart")
def chart(req: BirthIdentityRequest) -> dict:
    """Everything calculated for a birth. Record, chart facts, divisional charts, Dasha, yogas and transits."""
    return _bundle(req)


@app.post("/v1/ask")
def ask_question(req: AskRequest) -> dict:
    """Answer a question from chart evidence. Deterministic. No AI model and no outside service."""
    if not req.question.strip():
        raise HTTPException(422, {"error": "empty_question", "message": "Please type a question."})
    return ask(_bundle(req), req.question, req.depth, req.context_topic)


@app.post("/v1/learn")
def learn(req: BirthIdentityRequest) -> dict:
    return {"lessons": lessons(_bundle(req))}


@app.post("/v1/report.pdf")
def report_pdf(req: BirthIdentityRequest) -> Response:
    """Kundli and plain English reading as a PDF. Built in memory and returned. Nothing is stored."""
    from .report import build_pdf

    pdf = build_pdf(_bundle(req), datetime.now(timezone.utc))
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="my-janma-patrika.pdf"'})


@lru_cache(maxsize=2)
def _sample(day: str) -> dict:
    """A fixed, invented birth used only to show what a chart looks like. Recalculated once per day."""
    from datetime import date as _date, time as _time_of_day
    bundle = build_bundle(BirthInput(_date(1990, 1, 15), _time_of_day(6, 30), 12.9716, 77.5946, "Bengaluru, India", "Asia/Kolkata", None),
                          CalculationConfig())
    return {"label": "Sample chart. 15 January 1990, 6.30 am, Bengaluru", "record": bundle["record"],
            "vargas": {"1": bundle["vargas"]["1"]}, "running": bundle["running"]}


@app.get("/v1/sample")
def sample() -> dict:
    """The landing page preview. Real engine output for an invented birth, so the preview is never a mock up."""
    return _sample(datetime.now(timezone.utc).date().isoformat())


@app.get("/v1/topics")
def topics() -> dict:
    return {"areas": [{"key": k, "label": a["label"]} for k, a in AREAS.items()],
            "depths": ["simple", "detailed", "expert", "teach"]}


# Web interface. Static files only. Every astrological value shown in the
# browser comes from the endpoints above. The frontend computes nothing.
_WEB_DIR = Path(__file__).resolve().parent / "web"


@app.get("/", include_in_schema=False)
def index() -> Response:
    html = render_index((_WEB_DIR / "index.html").read_text(encoding="utf-8"), GOATCOUNTER_CODE)
    return Response(html, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=_WEB_DIR), name="static")
