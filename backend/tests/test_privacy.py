"""Privacy guards. Only the product is public. No user data leaves the machine or enters Git."""
import re
import subprocess
from datetime import date, time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.birth import BirthInput, calculate_birth_identity

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "backend" / "jyotisha" / "web"
ALLOWED_HOSTS = {"github.com", "www.w3.org", "127.0.0.1"}


def test_frontend_talks_to_no_third_party():
    # No analytics, fonts, trackers or outside scripts. The only outside link is the source code page.
    for f in WEB.iterdir():
        text = f.read_text()
        for host in re.findall(r"https?://([A-Za-z0-9.-]+)", text):
            assert host in ALLOWED_HOSTS, f"{f.name} references {host}"
        assert "sendBeacon" not in text and "XMLHttpRequest" not in text and "WebSocket" not in text
    js = (WEB / "app.js").read_text()
    assert set(re.findall(r'api\("(/[^"?]*)', js)) <= {"/v1/chart", "/v1/ask", "/v1/learn", "/v1/locations/search", "/v1/conventions"}
    assert "document.cookie" not in js


def test_browser_stores_inputs_only_under_one_key_and_can_delete_them():
    js = (WEB / "app.js").read_text()
    assert js.count("localStorage.setItem") == 1 and js.count("localStorage.removeItem") == 1
    assert "sessionStorage" not in js and "indexedDB" not in js


def _snapshot(folder: Path) -> dict:
    return {p: p.stat().st_mtime_ns for p in folder.rglob("*")
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
            and ".pytest_cache" not in p.parts and ".venv" not in p.parts}


def test_calculating_a_chart_writes_nothing_to_the_project_folder():
    before = _snapshot(ROOT)
    calculate_birth_identity(BirthInput(date(1975, 6, 15), time(10, 20), 13.08784, 80.27847, "Chennai"))
    client = TestClient(app)
    client.post("/v1/birth-identity", json={"birth_date": "1975-06-15", "birth_time": "10:20:00",
                                           "latitude": 13.08784, "longitude": 80.27847, "place_name": "Chennai"})
    client.get("/v1/locations/search", params={"q": "Chennai", "prefix": "true"})
    body = {"birth_date": "1975-06-15", "birth_time": "10:20:00", "latitude": 13.08784, "longitude": 80.27847}
    client.post("/v1/chart", json=body)
    client.post("/v1/ask", json={**body, "question": "Tell me about my career and the next five years"})
    client.post("/v1/learn", json=body)
    assert _snapshot(ROOT) == before


def test_consultation_uses_no_ai_service_and_no_network_library():
    # Answers come from the rule engine. No model provider, key or HTTP client appears in the backend.
    for f in (ROOT / "backend" / "jyotisha").rglob("*.py"):
        text = f.read_text()
        for banned in ("import requests", "import httpx", "urllib.request", "anthropic", "openai", "http.client", "import socket"):
            assert banned not in text, f"{f.name} contains {banned}"


def test_gitignore_blocks_exports_and_secrets():
    rules = (ROOT / ".gitignore").read_text().split()
    for needed in (".env", "*.png", "*.jpg", "*.pdf", "*.xlsx", "*.csv", "*.sqlite", "*.db", "profiles/",
                   "backend/tests/golden/private_*.csv"):
        assert needed in rules, needed


def test_tracked_files_are_product_files_only():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("Not a Git checkout")
    if not out.strip():
        pytest.skip("Not a Git checkout")
    allowed = {".py", ".md", ".json", ".sql", ".txt", ".se1", ".html", ".css", ".js", ".example", ".gitignore", ""}
    for name in out.split("\n"):
        if not name:
            continue
        p = Path(name)
        if name == "backend/tests/golden/reference_charts.csv":
            continue
        assert (p.suffix or p.name if p.name.startswith(".") else p.suffix) in allowed or p.name in {"Dockerfile", "LICENSE"}, name
