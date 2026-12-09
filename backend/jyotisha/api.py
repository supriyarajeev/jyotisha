"""HTTP API for Phase 2. Run with  uvicorn jyotisha.api:app --reload  from the backend folder."""
from __future__ import annotations

from datetime import date, time
from functools import lru_cache
from typing import Optional

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .birth import BirthInput, calculate_birth_identity
from .config import AYANAMSHAS, NODE_TYPES, CalculationConfig
from .ephemeris import EphemerisError
from .geocoding import OfflineGazetteer
from .timeres import AmbiguousLocalTime, TimeResolutionError
from .zodiac import RASHIS

app = FastAPI(
    title="Jyotisha Calculation API",
    version=__version__,
    description="Deterministic South Indian Parashari birth calculations. No interpretation.",
)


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
    place_name: str = ""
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


@app.post("/v1/birth-identity")
def birth_identity(req: BirthIdentityRequest) -> dict:
    try:
        config = CalculationConfig(ayanamsha=req.config.ayanamsha, node_type=req.config.node_type)
        record = calculate_birth_identity(
            BirthInput(req.birth_date, req.birth_time, req.latitude, req.longitude,
                       req.place_name, req.timezone_id, req.fold),
            config,
        )
    except AmbiguousLocalTime as exc:
        raise HTTPException(409, {"error": "ambiguous_local_time", "message": str(exc), "options": exc.options})
    except TimeResolutionError as exc:
        raise HTTPException(422, {"error": "time_resolution", "message": str(exc)})
    except EphemerisError as exc:
        raise HTTPException(503, {"error": "ephemeris", "message": str(exc)})
    except ValueError as exc:
        raise HTTPException(422, {"error": "invalid_input", "message": str(exc)})
    return record.to_dict()


# Web interface. Static files only. Every astrological value shown in the
# browser comes from the endpoints above. The frontend computes nothing.
_WEB_DIR = Path(__file__).resolve().parent / "web"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(_WEB_DIR / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=_WEB_DIR), name="static")
