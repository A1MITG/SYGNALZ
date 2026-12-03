"""In memoriam (2026-12-03): the banner, the running ticker and the /memorial page.

config/memorial.yaml lists people by hand. build() returns what the page shows
today: {"active": False}, or {"active": True, "banner": [people in the top banner], "people": [...]}.
scripts/build_memorial.py writes it to public/memorial.json and renders
public/memorial.html; with nobody active there is no page and no file, so the
whole section disappears. Nothing is picked from the news.
"""
import html
import logging
import os
import pathlib
from datetime import date, timedelta
from urllib.parse import urlsplit

import yaml

logger = logging.getLogger(__name__)

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "memorial.yaml"
TEMPLATE = ROOT / "app" / "static" / "memorial_template.html"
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


def _saturday_on_or_after(day):
    return day + timedelta(days=(5 - day.weekday()) % 7)


def _window(entry, ticker_days):
    """start..end. Without an `end`, a name stays until the first Saturday on or
    after start + ticker_days: the list is refreshed every Saturday, names that
    have had their week drop off, and with nobody left the section disappears."""
    start = _day(entry.get("start"))
    default_end = start and _saturday_on_or_after(start + timedelta(days=ticker_days))
    return start, _day(entry.get("end"), default_end)


def check(entry, min_sources, today, allow_placeholder=False, ticker_days=14):
    """Why this entry may not show, or "" if it may."""
    name = (entry.get("name") or "").strip()
    if not name:
        return "no name"
    if entry.get("active") is not True:
        return "not switched on (active: true)"
    if entry.get("placeholder") and not allow_placeholder:
        return "placeholder entry, test site only"
    try:
        start, end = _window(entry, ticker_days)
    except ValueError:
        return "start/end is not a date"
    if not start or not end:
        return "no start date"
    if not start <= today <= end:
        return f"outside {start} to {end}"
    if not entry.get("born") or not entry.get("died"):
        return "needs a birth year and a year of death (born: 1930, died: 2026)"
    if not (entry.get("tribute") or "").strip():
        return "needs a tribute line"
    if (entry.get("quote") or "").strip() and not (entry.get("quote_source") or "").strip():
        return "a quote needs where it comes from"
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


def _slug(name):
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def _person(entry, today, ticker_days=14):
    banner_until = _day(entry.get("banner_until"))
    return {
        "slug": _slug(entry["name"]),
        "name": entry["name"].strip(),
        "born": str(entry["born"]),
        "died": str(entry.get("died") or ""),
        "description": str(entry.get("description") or ""),
        "tribute": entry["tribute"].strip(),
        "quote": str(entry.get("quote") or "").strip(),
        "quote_source": str(entry.get("quote_source") or "").strip(),
        "placeholder": bool(entry.get("placeholder")),
        "until": _window(entry, ticker_days)[1].isoformat(),
        "banner": bool(entry.get("banner")) and bool(banner_until and today <= banner_until),
        "sources": [{"outlet": s["outlet"], "url": s["url"]} for s in entry["sources"]],
    }


def build(today=None, cfg=None, allow_placeholder=None):
    today = today or date.today()
    cfg = load() if cfg is None else cfg
    if allow_placeholder is None:
        allow_placeholder = os.environ.get("MEMORIAL_ALLOW_PLACEHOLDER") == "1"
    minimum = int(cfg.get("min_sources") or 2)
    days = int(cfg.get("ticker_days") or 14)
    people = []
    for entry in cfg.get("entries") or []:
        why = check(entry, minimum, today, allow_placeholder, days)
        if why:
            if entry.get("active") is True:
                print(f"memorial: {entry.get('name')} not shown: {why}")
            continue
        people.append(_person(entry, today, days))
    if not people:
        return dict(OFF)
    banner = [p for p in people if p["banner"]]
    return {"active": True, "banner": banner, "people": people}


def _life(p):
    return f"{p['born']}\u2013{p['died']}"


def render(data, template=None):
    """The /memorial page: one card per person, every string escaped."""
    esc = html.escape
    cards = []
    for p in data["people"]:
        quote = (f'<blockquote>“{esc(p["quote"])}”<cite>{esc(p["quote_source"])}</cite></blockquote>'
                 if p["quote"] else "")
        links = " · ".join(f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["outlet"])}</a>'
                           for s in p["sources"])
        cards.append(
            f'<article class="card" id="{esc(p["slug"])}"><h2>{esc(p["name"])}</h2>'
            f'<p class="life">{esc(_life(p))}</p><p class="desc">{esc(p["description"])}</p>'
            f'<p class="tribute">{esc(p["tribute"])}</p>{quote}'
            f'<p class="src">Reported by {links}</p></article>')
    page = pathlib.Path(template or TEMPLATE).read_text(encoding="utf-8")
    return page.replace("<!--CARDS-->", "\n".join(cards))
