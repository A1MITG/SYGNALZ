"""In-memoriam banner (2026-12-03).

config/memorial.yaml lists people by hand. build() returns the one banner to
show today (or {"active": False}); scripts/build_memorial.py writes it to
public/memorial.json and the page draws it. Nothing is picked from the news.
"""
import logging
import os
import pathlib
from datetime import date, timedelta
from urllib.parse import urlsplit

import yaml

logger = logging.getLogger(__name__)

CONFIG = pathlib.Path(__file__).resolve().parents[1] / "config" / "memorial.yaml"
OFF = {"active": False}


def load(path=CONFIG):
    return yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8")) or {}


def _host(url):
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme != "https" or not parts.hostname:
        return ""
    host = parts.hostname.lower()
    return host[4:] if host.startswith("www.") else host


def _day(value, default=None):
    if not value:
        return default
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def check(entry, min_sources, today, allow_placeholder=False):
    """Why this entry may not show, or "" if it may."""
    name = (entry.get("name") or "").strip()
    if not name:
        return "no name"
    if entry.get("active") is not True:
        return "not switched on (active: true)"
    if entry.get("placeholder") and not allow_placeholder:
        return "placeholder entry, test site only"
    try:
        start = _day(entry.get("start"))
        end = _day(entry.get("end"), start and start + timedelta(days=3))
    except ValueError:
        return "start/end is not a date"
    if not start or not end:
        return "no start date"
    if not start <= today <= end:
        return f"outside {start} to {end}"
    if not (entry.get("quote") or "").strip() or not (entry.get("quote_source") or "").strip():
        return "needs a quote and where it comes from"
    seen = set()
    for src in entry.get("sources") or []:
        host = _host(src.get("url") or "")
        if not host or not (src.get("outlet") or "").strip():
            continue
        if name.lower().split()[-1] not in (src.get("headline") or "").lower():
            continue
        seen.add(host)
    if len(seen) < min_sources:
        return (f"{len(seen)} confirming report(s) from different outlets, needs {min_sources} "
                "(https link, outlet name, headline naming the person)")
    return ""


def build(today=None, cfg=None, allow_placeholder=None):
    today = today or date.today()
    cfg = load() if cfg is None else cfg
    if allow_placeholder is None:
        allow_placeholder = os.environ.get("MEMORIAL_ALLOW_PLACEHOLDER") == "1"
    minimum = int(cfg.get("min_sources") or 2)
    for entry in cfg.get("entries") or []:
        why = check(entry, minimum, today, allow_placeholder)
        if why:
            if entry.get("active") is True:
                logger.warning("memorial: %s not shown: %s", entry.get("name"), why)
                print(f"memorial: {entry.get('name')} not shown: {why}")
            continue
        return {
            "active": True,
            "name": entry["name"].strip(),
            "years": str(entry.get("years") or ""),
            "description": str(entry.get("description") or ""),
            "quote": entry["quote"].strip(),
            "quote_source": entry["quote_source"].strip(),
            "photo": str(entry.get("photo") or ""),
            "placeholder": bool(entry.get("placeholder")),
            "sources": [{"outlet": s["outlet"], "url": s["url"]} for s in entry["sources"]],
        }
    return dict(OFF)
