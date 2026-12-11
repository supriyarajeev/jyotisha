"""HTTP API for Phase 2. Run with  uvicorn jyotisha.api:app --reload  from the backend folder."""
from __future__ import annotations

import logging

from . import modes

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
from . import guide, taxonomy
from .consult import _timing_answer, AREAS, AREA_PARTS, _area_answer, areas_summary, ask
from . import interpret, memory
from .insight import period_profile, profiles, time_sensitivity
from .learn import lessons
from .config import AYANAMSHAS, NODE_TYPES, CalculationConfig
from .ephemeris import EphemerisError
from .geocoding import OfflineGazetteer
from .timeres import AmbiguousLocalTime, TimeResolutionError
from .zodiac import RASHIS

app = FastAPI(
    title="My Janma Patrika Calculation API",
    version=__version__,
    description="Deterministic Parashari Jyotisha calculations and rule based readings.",
)
# Chart responses are about 100 KB of text. Compression cuts that by roughly nine tenths on slow connections.
app.add_middleware(GZipMiddleware, minimum_size=1024)


# Public deployment guards ------------------------------------------------------
# Rate limit per client address. Heavy endpoints compute a full chart on every call.
RATE_LIMIT_PER_MIN = int(os.environ.get("JYOTISHA_RATE_LIMIT_PER_MIN", "40"))
LIGHT_LIMIT_PER_MIN = RATE_LIMIT_PER_MIN * 6
_HEAVY = ("/v1/chart", "/v1/ask", "/v1/learn", "/v1/birth-identity", "/v1/report.pdf", "/v1/reports.zip")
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


@app.on_event("startup")
async def _limit_concurrency() -> None:
    """The server's default lets 40 requests be worked on at once. On a small instance that many reports at the same moment
    use more memory than there is. A few at a time is as fast on a fraction of a processor, and the rest wait in line."""
    import anyio.to_thread
    anyio.to_thread.current_default_thread_limiter().total_tokens = memory.THREADS
    memory.log("startup", version=__version__, threads=memory.THREADS, pdf_slots=memory.PDF_SLOTS, workers=os.environ.get("WEB_CONCURRENCY", "unset"))


@app.exception_handler(memory.Busy)
async def _busy(request: Request, exc: memory.Busy):
    return JSONResponse({"detail": {"error": "busy", "message": "Several reports are being prepared at the moment. Please try again in a minute."}},
                        status_code=429, headers={"Retry-After": "30", **SECURITY_HEADERS})


@app.middleware("http")
async def guards(request: Request, call_next):
    path = request.url.path
    began = _time.monotonic()
    if path.startswith("/v1/") and path != "/v1/health":
        client = request.client.host if request.client else "unknown"
        heavy = path in _HEAVY
        if not _allow(f"{client}|{'h' if heavy else 'l'}", RATE_LIMIT_PER_MIN if heavy else LIGHT_LIMIT_PER_MIN, _time.monotonic()):
            return JSONResponse({"detail": {"error": "rate_limited", "message": "Too many requests. Please wait a minute and try again."}},
                                status_code=429, headers={"Retry-After": "60", **SECURITY_HEADERS})
    response = await call_next(request)
    if path.startswith("/v1/") and path not in ("/v1/health", "/v1/locations/search"):
        # The address of the route only. Never the query, the body, the place or the visitor's address.
        memory.log("request_done", route=path, status=response.status_code, ms=round((_time.monotonic() - began) * 1000))
    for k, v in SECURITY_HEADERS.items():
        response.headers.setdefault(k, v)
    if path.startswith("/v1/"):
        response.headers["Cache-Control"] = "no-store"        # chart data is personal. Never cache it
    elif path.startswith("/static/fonts/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"        # always ask the server, so a new release shows at once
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


@app.get("/v1/sources")
def sources_register() -> dict:
    """What the engine actually uses. Libraries loaded by this running process, the rule register and the verification status of each rule."""
    from . import sources
    return sources.summary()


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
    try:
        results = _gazetteer().search(q, country, max(1, min(limit, 25)), prefix=prefix)
    except Exception:
        # The reason goes to the server log. The typed text is never logged.
        logging.getLogger("jyotisha").exception("place search failed")
        raise HTTPException(503, {"error": "location_lookup_unavailable",
                                  "message": "The place search is not available just now. Please try again in a moment, or enter the coordinates instead."})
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
    mode: Optional[str] = Field(None, pattern="^(simple|technical)$",
                                description="Explain the answer named by context_topic in this mode, in place of answering a new question")


def _bundle(req: BirthIdentityRequest) -> dict:
    _check_request(req)
    with memory.stage("chart"):
        bundle = _guarded(lambda: build_bundle(
            BirthInput(req.birth_date, req.birth_time, req.latitude, req.longitude,
                       req.place_name, req.timezone_id, req.fold),
            CalculationConfig(ayanamsha=req.config.ayanamsha, node_type=req.config.node_type),
        ))
    _check_not_future(bundle["record"]["resolved_time"]["utc"])
    return bundle


@app.post("/v1/chart")
def chart(req: BirthIdentityRequest) -> dict:
    """Everything calculated for a birth. Record, chart facts, divisional charts, Dasha, yogas, transits,
    a profile of each graha, and what would change if the birth time were a few minutes off."""
    bundle = _houses_by_sign(_bundle(req))
    bundle["profiles"] = profiles(bundle)
    bundle["time_sensitivity"] = _guarded(lambda: time_sensitivity(
        BirthInput(req.birth_date, req.birth_time, req.latitude, req.longitude, req.place_name, req.timezone_id, req.fold),
        CalculationConfig(ayanamsha=req.config.ayanamsha, node_type=req.config.node_type)))
    for name, prof in bundle["profiles"].items():
        prof["simple"] = guide.planet_simple(bundle, name)
    bundle["dasha_simple"] = guide.dasha_simple(bundle)
    bundle["yogas"] = guide.yoga_audit(bundle)
    bundle["glossary"] = guide.glossary(bundle)
    bundle["versions"] = taxonomy.versions()
    full = interpret.build(bundle)
    # One interpretation of the chart. The Overview, the yoga readings, Ask Jyotisha and both reports all read from it.
    bundle["interpretation"] = {k: full[k] for k in ("version", "as_of", "age", "stage", "overview", "yogas", "periods", "planets", "note")}
    for name, prof in bundle["profiles"].items():          # the personal meaning leads. Placement detail follows for those who want it
        if full["planets"].get(name):
            prof["simple"] = [{**prof["simple"][0], "heading": "What this means in your life", "text": full["planets"][name]}] + list(prof["simple"])
    return {k: v for k, v in bundle.items() if not k.startswith("_")}


class AreaRequest(BirthIdentityRequest):
    area: str = Field(..., max_length=40)


@app.post("/v1/area")
def area(req: AreaRequest) -> dict:
    """The full reading for one of the 16 life areas, with houses, lords, evidence for and against, divisional
    chart evidence, Dasha timing and what cannot be concluded."""
    key = taxonomy.resolve(req.area)                 # canonical id, engine key or an older name
    if key is None:
        raise HTTPException(422, {"error": "unknown_area", "message": "That life area is not one of the 16 covered."})
    now = datetime.now(timezone.utc)
    if key == taxonomy.TIMING_KEY:
        out = _timing_answer(_bundle(req), now)
        out["simple"] = {"what": "This area is about " + taxonomy.DEFINITION[key][0].lower() + taxonomy.DEFINITION[key][1:],
                         "why_houses": "This area has no houses of its own. It brings together the Vimshottari Dasha periods and the other fifteen areas.",
                         "in_chart": [], "rating_meaning": "No assessment label is given here, because timing is a matter of emphasis and not of strength.", "example": ""}
        return out
    req.area = key
    out = _area_answer(_bundle(req), req.area, "detailed", "all", now, "")
    # The page shows three parts by default. What the area represents, what this chart suggests, what to take away.
    # Everything technical is in out["reasoning"], each fact once, and is opened only if the reader asks for it.
    keep = {"What this area represents", "Overall assessment"} | {h for h, _ in AREA_PARTS}
    out["plain_answer"] = [b for b in out["plain_answer"] if b["heading"] in keep]
    out["tables"], out["windows"] = [], []
    return out


@app.post("/v1/areas")
def areas(req: BirthIdentityRequest) -> dict:
    """All 16 life areas at a glance. The rating of each and the counts behind it."""
    return {"areas": areas_summary(_bundle(req))}


class PeriodRequest(BirthIdentityRequest):
    mahadasha: str = Field(..., max_length=10)
    antardasha: Optional[str] = Field(None, max_length=10)


@app.post("/v1/period")
def period(req: PeriodRequest) -> dict:
    """Why a Dasha period is read the way it is, from the period lords' place in the birth chart."""
    lords = {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}
    if req.mahadasha not in lords or (req.antardasha is not None and req.antardasha not in lords):
        raise HTTPException(422, {"error": "unknown_lord", "message": "That is not one of the nine Dasha lords."})
    return _guarded(lambda: period_profile(_bundle(req), req.mahadasha, req.antardasha))


@app.post("/v1/ask")
def ask_question(req: AskRequest) -> dict:
    """Answer a question from chart evidence. Deterministic rules. No outside service."""
    if not req.question.strip():
        raise HTTPException(422, {"error": "empty_question", "message": "Please type a question."})
    if req.mode:
        # The mode is its own instruction. It is never guessed from the wording of the question.
        try:
            return modes.explain(_bundle(req), req.context_topic or "", req.mode)
        except ValueError:
            raise HTTPException(422, {"error": "no_such_mode", "message": "This answer has no separate simple or technical version."})
    out = ask(_bundle(req), req.question, req.depth, req.context_topic)
    out["modes"] = list(modes.MODES) if modes.supports(out.get("topic")) else []
    return out


@app.post("/v1/learn")
def learn(req: BirthIdentityRequest) -> dict:
    return {"lessons": lessons(_bundle(req))}


REPORTS = {   # kind -> (file name, title). The three reports a visitor keeps, in the order the Downloads tab shows them.
    "kundali": ("Janma-Kundali.pdf", "Traditional Janma Kundali"),
    "essential": ("Janma-Patrika-Essential.pdf", "Essential Janma Patrika"),
    "comprehensive": ("Janma-Patrika-Comprehensive.pdf", "Comprehensive Janma Patrika"),
}


def _build_report(bundle: dict, kind: str, paper: str, now: datetime) -> bytes:
    from .report import build_kundali, build_pdf, verify_export

    verify_export(bundle)                       # refuses to print a chart that disagrees with the calculation record
    with memory.pdf_slot(kind):                 # a few reports at a time. The memory a report used is handed back when it is done
        return build_kundali(bundle, now, paper) if kind == "kundali" else build_pdf(bundle, now, kind)


def _pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", pdf))


def _export_guard(fn):
    from .report import ExportMismatch
    try:
        return fn()
    except ExportMismatch as exc:
        raise HTTPException(500, {"error": "export_mismatch", "message": "The report was not created because its chart data did not match the calculation. "
                                                                        f"Please calculate the chart again. Detail. {exc}"})


@app.post("/v1/report.pdf")
def report_pdf(req: BirthIdentityRequest, kind: str = "kundali", varga: Optional[int] = None, paper: str = "letter") -> Response:
    """A birth chart PDF. Built in memory from a fresh calculation and returned. Nothing is stored or reused.

    kind      kundali, the one page landscape Janma Kundali (the default). essential, two pages with D1, D9, positions
              and the Dasha reference. comprehensive, every divisional chart, yoga analysis and the life area readings.
    paper     letter or a4, for the one page Kundali.
    varga     when given, returns that one divisional chart alone.
    """
    from .report import PAPERS, build_pdf, verify_export
    from .vargas import VARGAS

    if kind not in REPORTS:
        raise HTTPException(422, {"error": "unknown_report", "message": "Choose the Kundali, the essential or the comprehensive report."})
    if varga is not None and varga not in VARGAS:
        raise HTTPException(422, {"error": "unknown_varga", "message": "That divisional chart is not available."})
    if paper not in PAPERS:
        raise HTTPException(422, {"error": "unknown_paper", "message": "Choose letter or a4."})
    now = datetime.now(timezone.utc)
    bundle = _bundle(req)
    if varga is not None:
        def one():
            verify_export(bundle)
            with memory.pdf_slot("single_chart"):
                return build_pdf(bundle, now, "comprehensive", varga)
        pdf, name = _export_guard(one), f"Janma-Patrika-D{varga}.pdf"
    else:
        pdf, name = _export_guard(lambda: _build_report(bundle, kind, paper, now)), REPORTS[kind][0]
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "X-Report-Pages": str(_pages(pdf)),
                             "X-Report-Fingerprint": bundle["record"]["fingerprint"][:16]})


@app.post("/v1/reports.zip")
def reports_zip(req: BirthIdentityRequest, paper: str = "letter") -> Response:
    """All three reports in one ZIP, built in memory from one calculation. Nothing is stored."""
    import zipfile
    from io import BytesIO
    from .report import PAPERS

    if paper not in PAPERS:
        raise HTTPException(422, {"error": "unknown_paper", "message": "Choose letter or a4."})
    now = datetime.now(timezone.utc)
    bundle = _bundle(req)
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for kind, (name, _) in REPORTS.items():
            z.writestr(name, _export_guard(lambda k=kind: _build_report(bundle, k, paper, now)))
    return Response(content=buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="Janma-Patrika-Reports.zip"',
                             "X-Report-Fingerprint": bundle["record"]["fingerprint"][:16]})


def _houses_by_sign(bundle: dict) -> dict:
    """For each chart, the house number of every sign, counted by whole sign from that chart's Lagna.
    The page draws these numbers. It never works them out."""
    for v in bundle["vargas"].values():
        lagna = v["placements"]["Lagna"]
        v["house_of_sign"] = {str(s): (s - lagna) % 12 + 1 for s in range(1, 13)}
    return bundle


@lru_cache(maxsize=2)
def _sample(day: str) -> dict:
    """A fixed, invented birth used only to show what a chart looks like. Recalculated once per day."""
    from datetime import date as _date, time as _time_of_day
    bundle = build_bundle(BirthInput(_date(1990, 1, 15), _time_of_day(6, 30), 12.9716, 77.5946, "Bengaluru, India", "Asia/Kolkata", None),
                          CalculationConfig())
    _houses_by_sign(bundle)
    return {"label": "Sample chart. 15 January 1990, 6.30 am, Bengaluru", "record": bundle["record"],
            "vargas": {"1": bundle["vargas"]["1"]}, "running": bundle["running"]}


@app.get("/v1/sample")
def sample() -> dict:
    """The landing page preview. Real engine output for an invented birth, so the preview is never a mock up."""
    return _sample(datetime.now(timezone.utc).date().isoformat())


@app.get("/v1/topics")
def topics() -> dict:
    return {"areas": [{"id": i, "key": k, "label": label, "definition": d} for i, k, label, d, *_ in taxonomy.LIFE_AREAS],
            "taxonomy_version": taxonomy.TAXONOMY_VERSION, "aliases": taxonomy.ALIASES, "depths": ["simple", "detailed", "expert", "teach"]}


# Web interface. Static files only. Every astrological value shown in the
# browser comes from the endpoints above. The frontend computes nothing.
_WEB_DIR = Path(__file__).resolve().parent / "web"


@app.get("/", include_in_schema=False)
def index() -> Response:
    html = render_index((_WEB_DIR / "index.html").read_text(encoding="utf-8"), GOATCOUNTER_CODE)
    return Response(html, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=_WEB_DIR), name="static")
