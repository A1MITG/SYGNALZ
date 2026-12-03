"""In memoriam (2026-12-03): the banner, the running ticker and the /memorial page.

config/memorial.yaml lists people by hand. build() returns what the page shows
today: {"active": False}, or {"active": True, "banner": [people in the top banner], "people": [...]}.
scripts/build_memorial.py writes it to public/memorial.json and renders
public/memorial.html; with nobody active there is no page and no file, so the
whole section disappears. Nothing is picked from the news.
"""
import html
import json
import logging
import os
import pathlib
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote as urlquote, urlsplit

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


def _window(entry, ticker_days):
    """start..end. Without an `end` a name is carried for `ticker_days` day(s)
    after start (default 1: the day it is reported, kept 24 hours), then drops
    off; with nobody left the section disappears."""
    start = _day(entry.get("start"))
    return start, _day(entry.get("end"), start and start + timedelta(days=ticker_days))


def _picked_up(entry):
    """When the news was picked up (ISO datetime with offset, e.g. the first outlet's report
    time), or None. A name with this runs 24 hours from that moment, not to midnight."""
    raw = entry.get("picked_up")
    if not raw:
        return None
    t = raw if isinstance(raw, datetime) else datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _expires(entry, ticker_days):
    """(until, is_datetime): the exact moment for picked_up names, else the end date."""
    t = _picked_up(entry)
    if t:
        return (t + timedelta(hours=24)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), True
    return _window(entry, ticker_days)[1].isoformat(), False


def check(entry, min_sources, today, allow_placeholder=False, ticker_days=1, now=None):
    """Why this entry may not show, or "" if it may."""
    name = (entry.get("name") or "").strip()
    if not name:
        return "no name"
    if entry.get("active") is not True:
        return "not switched on (active: true)"
    if entry.get("placeholder") and not allow_placeholder:
        return "placeholder entry, test site only"
    try:
        picked = _picked_up(entry)
        start, end = _window(entry, ticker_days)
    except ValueError:
        return "start/end/picked_up is not a date"
    if picked:
        now = now or datetime.now(timezone.utc)
        if not picked <= now <= picked + timedelta(hours=24):
            return f"more than 24 hours since it was picked up ({picked.isoformat()})"
    else:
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
        host = _host(src.get("host_url") or src.get("url") or "")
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


def _person(entry, today, ticker_days=1):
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
        "auto": bool(entry.get("auto")),
        "until": _expires(entry, ticker_days)[0],
        "wiki": str(entry.get("wiki") or ""),
        "banner": bool(entry.get("banner")) and bool(banner_until and today <= banner_until),
        "sources": [{"outlet": s["outlet"], "url": s["url"]} for s in entry["sources"]],
    }


def _same_person(a, b):
    """"Michael Caine" and "Sir Michael Caine" are one person: same last word, and one
    first-name list inside the other."""
    x, y = a.lower().split(), b.lower().split()
    return bool(x and y) and x[-1] == y[-1] and (set(x) <= set(y) or set(y) <= set(x))


def load_auto(path=None):
    path = pathlib.Path(path or ROOT / "public" / "memorial_auto.json")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def build(today=None, cfg=None, allow_placeholder=None, auto=None, allow_auto=None, now=None):
    now = now or (datetime.combine(today, datetime.min.time(), timezone.utc) + timedelta(hours=12) if today else datetime.now(timezone.utc))
    today = today or now.date()
    cfg = load() if cfg is None else cfg
    if allow_placeholder is None:
        allow_placeholder = os.environ.get("MEMORIAL_ALLOW_PLACEHOLDER") == "1"
    minimum = int(cfg.get("min_sources") or 2)
    days = int(cfg.get("ticker_days") or 1)
    if allow_auto is None:
        allow_auto = os.environ.get("MEMORIAL_ALLOW_AUTO") == "1"
    confirmed = [str(n) for n in cfg.get("confirmed") or []]
    entries = list(cfg.get("entries") or [])
    # Detected names (app/passings.py): shown on the test site; on the live site only once
    # you list the name under `confirmed:`. A name already listed by hand is not repeated.
    for cand in (load_auto() if auto is None else auto):
        if any(_same_person(cand.get("name", ""), str(e.get("name", ""))) for e in entries):
            continue
        if allow_auto or any(_same_person(cand.get("name", ""), n) for n in confirmed):
            entries.append(cand)
    people = []
    for entry in entries:
        why = check(entry, minimum, today, allow_placeholder, days, now)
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


def grid(n):
    """(columns, rows) that fill the page: 1 name full page, 2 side by side, 3 in a row,
    4 as two rows of two, then three across."""
    cols = n if n <= 3 else 2 if n == 4 else 3 if n <= 9 else 4
    return cols, -(-n // cols)


def render(data, template=None):
    """The /memorial page: one card per person, every string escaped."""
    esc = html.escape
    cards = []
    for p in data["people"]:
        quote = (f'<blockquote>“{esc(p["quote"])}”<cite>{esc(p["quote_source"])}</cite></blockquote>'
                 if p["quote"] else "")
        links = " · ".join(f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["outlet"])}</a>'
                           for s in p["sources"])
        wiki = p.get("wiki") or "https://en.wikipedia.org/wiki/" + urlquote(p["name"].replace(" ", "_"))
        cards.append(
            f'<article class="card" id="{esc(p["slug"])}"><h2>{esc(p["name"])}</h2>'
            f'<p class="life">{esc(_life(p))}</p><p class="desc">{esc(p["description"])}</p>'
            f'<p class="tribute">{esc(p["tribute"])}</p>{quote}'
            f'<a class="wiki" href="{esc(wiki)}" rel="noopener">Their life on Wikipedia &rarr;</a>'
            f'<p class="src">Reported by {links}</p></article>')
    page = pathlib.Path(template or TEMPLATE).read_text(encoding="utf-8")
    cols, rows = grid(len(cards))
    return page.replace("<!--GRID-->", f"--cols:{cols};--rows:{rows}").replace("<!--CARDS-->", "\n".join(cards))
