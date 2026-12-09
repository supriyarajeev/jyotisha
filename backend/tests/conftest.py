import os
import sys
from pathlib import Path

# The test suite makes far more calls per minute than one visitor would. The limiter has its own test.
os.environ.setdefault("JYOTISHA_RATE_LIMIT_PER_MIN", "100000")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import socket
import threading
import time as _time

import pytest


# Shared by every browser test. A real server on a free port and a real Chrome.
@pytest.fixture(scope="session")
def live_server():
    uvicorn = pytest.importorskip("uvicorn")
    sock = socket.socket(); sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]; sock.close()
    server = uvicorn.Server(uvicorn.Config(_app(), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        _time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as pw:
        try:
            b = pw.chromium.launch(channel="chrome")
        except Exception:
            try:
                b = pw.chromium.launch()
            except Exception as exc:          # no browser installed on this machine
                pytest.skip(f"No browser available for the interface test ({exc.__class__.__name__})")
        yield b
        b.close()


def _app():
    from jyotisha.api import app
    return app

