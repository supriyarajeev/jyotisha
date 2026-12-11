"""Keeping the service inside a small instance, and saying how much memory it is using.

Three things live here. A reading of the memory the process holds. One line of structured log per stage, with no birth details,
no place and no question text in it. And limits on how many memory heavy jobs run at the same moment, because each report being
built at once adds several megabytes that the allocator is slow to give back.
"""
from __future__ import annotations

import ctypes
import json
import os
import threading
import time
from contextlib import contextmanager

THREADS = int(os.environ.get("JYOTISHA_THREADS", "6"))            # requests worked on at the same moment. The rest wait their turn
PDF_SLOTS = int(os.environ.get("JYOTISHA_PDF_SLOTS", "2"))        # reports built at the same moment
PDF_WAIT = float(os.environ.get("JYOTISHA_PDF_WAIT", "45"))       # seconds a report request waits for a slot before it is told the service is busy
LOG = os.environ.get("JYOTISHA_MEMORY_LOG", "1") != "0"
_pdf = threading.BoundedSemaphore(PDF_SLOTS)
_page = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096
try:
    _libc = ctypes.CDLL("libc.so.6")
    _libc.malloc_trim.argtypes = [ctypes.c_size_t]
except (OSError, AttributeError):
    _libc = None


class Busy(Exception):
    """Too many memory heavy jobs are already running."""


def rss_mb() -> int:
    """Memory the process holds now, in megabytes. Zero where the system does not say."""
    try:
        with open("/proc/self/statm") as f:
            return int(f.read().split()[1]) * _page // (1024 * 1024)
    except (OSError, ValueError, IndexError):
        return 0


def log(event: str, **fields) -> None:
    """One line of JSON on standard output. Only counts, durations, kinds and versions are ever passed in. Never who or where."""
    if LOG:
        print(json.dumps({"event": event, "rss_mb": rss_mb(), **fields}, separators=(",", ":")), flush=True)


def trim() -> None:
    """Hand freed memory back to the system. Without this the allocator keeps what a large job used."""
    if _libc is not None:
        try:
            _libc.malloc_trim(0)
        except Exception:
            pass


@contextmanager
def stage(name: str, **fields):
    """Log the start and the end of one stage, with how long it took and the memory before and after."""
    began, before = time.monotonic(), rss_mb()
    log(name + "_start", **fields)
    try:
        yield
    finally:
        log(name + "_end", ms=round((time.monotonic() - began) * 1000), rss_before_mb=before, **fields)


@contextmanager
def pdf_slot(kind: str):
    """At most PDF_SLOTS reports are built at once. A request that cannot get a slot in time is told to try again, and holds no memory while it waits."""
    if not _pdf.acquire(timeout=PDF_WAIT):
        log("pdf_busy", kind=kind)
        raise Busy()
    try:
        with stage("pdf", kind=kind):
            yield
    finally:
        _pdf.release()
        trim()
