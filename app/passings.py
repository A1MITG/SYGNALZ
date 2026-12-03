"""Detect same-day reports of notable people's deaths (2026-12-03).

detect() searches the last day's news, groups headlines by the person they name
and keeps a name only when ALL hold:
  - at least `min_outlets` different outlets reported it (different publishers),
  - Wikipedia has a page for the person that gives a death date within the last
    few days and a birth year (this is what filters hoaxes and non-notable names).
The result is a list of candidates shaped like config/memorial.yaml entries
(`auto: true`). app/memorial.py shows them on the test site; on the live site a
candidate shows only after its name is listed under `confirmed:` in the config.

Network access is injected (`get`) so tests run offline.
"""
import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlsplit

QUERIES = ['"dies at"', '"passes away"', '"dead at"', '"has died"', 'obituary']
SEARCH = "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q={q}+when:1d"
WIKI = "https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
MIN_OUTLETS = 3
MAX_DEATH_AGE_DAYS = 4

_NAME = r"(?P<name>[A-Z][\w.'’\-]+(?: (?:[A-Z][\w.'’\-]+|de|van|von|da|bin|al|el)){1,3})"
_VERB = r"(?:dies|dead|has died|died|passes away|passed away|dies aged|dead aged)"
HEADLINE = [
    re.compile(r"^(?:Obituary:?|Remembering|RIP:?)\s+" + _NAME + r"\b"),
    re.compile(r"^" + _NAME + r"(?:,[^,]{2,80},|,[^,]{2,80})?\s+" + _VERB + r"\b"),
    re.compile(r"^" + _NAME + r"\s+obituary\b", re.I),
]
NOT_NAMES = {"Breaking News", "Live Updates", "Latest News"}


def _publisher(item):
    src = item.find("source")
    if src is None:
        return "", ""
    url = src.get("url") or ""
    host = (urlsplit(url).hostname or "").lower()
    return (src.text or "").strip(), host[4:] if host.startswith("www.") else host


def parse_feed(xml_text):
    out = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        outlet, host = _publisher(item)
        if outlet and title.endswith(" - " + outlet):
            title = title[: -len(outlet) - 3].strip()
        try:
            when = parsedate_to_datetime(item.findtext("pubDate") or "")
        except (TypeError, ValueError):
            when = None
        out.append({"title": title, "link": (item.findtext("link") or "").strip(),
                    "outlet": outlet, "host": host, "when": when})
    return out


def name_in(title):
    for rx in HEADLINE:
        m = rx.match(title)
        if m:
            name = m.group("name").strip()
            if name not in NOT_NAMES and len(name.split()) >= 2:
                return name
    return ""


def group(items, now, min_outlets=MIN_OUTLETS):
    """name -> {"outlets": {host: item}} for names reported by enough outlets in the last 36h."""
    names = {}
    for it in items:
        if not it["host"] or not it["outlet"]:
            continue
        if it["when"] and now - it["when"] > timedelta(hours=36):
            continue
        name = name_in(it["title"])
        if name:
            names.setdefault(name, {}).setdefault(it["host"], it)
    return {n: o for n, o in names.items() if len(o) >= min_outlets}


MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], 1)}
_MON = "(" + "|".join(MONTHS) + ")"
# Wikipedia's lead: "(14 March 1933 \u2013 1 December 2026)" or "(March 14, 1933 \u2013 December 1, 2026)"
_RANGE_DMY = re.compile(r"(?:(\d{1,2}) " + _MON + r" )?(\d{4})\s*[\u2013\u2014-]\s*(\d{1,2}) " + _MON + r" (\d{4})")
_RANGE_MDY = re.compile(r"(?:" + _MON + r" (\d{1,2}), )?(\d{4})\s*[\u2013\u2014-]\s*" + _MON + r" (\d{1,2}), (\d{4})")
_DIED = re.compile(r"died (?:on )?(?:(\d{1,2}) " + _MON + r" (\d{4})|" + _MON + r" (\d{1,2}), (\d{4}))")
_BORN = re.compile(r"born[^)]*?(\d{4})")


def _death_and_birth_year(text):
    m = _RANGE_DMY.search(text)
    if m:
        return date(int(m.group(6)), MONTHS[m.group(5)], int(m.group(4))), int(m.group(3))
    m = _RANGE_MDY.search(text)
    if m:
        return date(int(m.group(6)), MONTHS[m.group(4)], int(m.group(5))), int(m.group(3))
    d, b = _DIED.search(text), _BORN.search(text)
    if d and b:
        if d.group(1):
            return date(int(d.group(3)), MONTHS[d.group(2)], int(d.group(1))), int(b.group(1))
        return date(int(d.group(6)), MONTHS[d.group(4)], int(d.group(5))), int(b.group(1))
    return None


def verify(summary, today):
    """From a Wikipedia summary dict: (born_year, died_year, description) or None.
    Needs a death date within the last few days and a birth year."""
    if not summary or summary.get("type") != "standard":
        return None
    found = _death_and_birth_year(summary.get("extract") or "")
    if not found:
        return None
    died, born = found
    if not 0 <= (today - died).days <= MAX_DEATH_AGE_DAYS:
        return None
    desc = (summary.get("description") or "").strip()
    return born, died.year, desc[:1].upper() + desc[1:]


def detect(get, today=None, now=None, min_outlets=MIN_OUTLETS):
    """Candidates for today. `get(url)` returns text or raises."""
    now = now or datetime.now(timezone.utc)
    today = today or now.date()
    items = []
    for q in QUERIES:
        try:
            items += parse_feed(get(SEARCH.format(q=quote(q))))
        except Exception as exc:
            print(f"passings: search failed ({q}): {exc}")
    out = []
    for name, outlets in sorted(group(items, now, min_outlets).items()):
        try:
            summary = json.loads(get(WIKI.format(title=quote(name.replace(" ", "_")))))
        except Exception:
            continue
        v = verify(summary, today)
        if not v:
            print(f"passings: {name} reported by {len(outlets)} outlets but not confirmed by Wikipedia, skipped")
            continue
        born, died, desc = v
        wiki = ((summary.get("content_urls") or {}).get("desktop") or {}).get("page") or \
            "https://en.wikipedia.org/wiki/" + quote(name.replace(" ", "_"))
        picked = min((it["when"] for it in outlets.values() if it["when"]), default=now)
        out.append({
            "name": name, "born": born, "died": died, "description": desc,
            "tribute": f"{desc}." if desc else f"{name} has died.",
            "start": today.isoformat(), "active": True, "auto": True, "wiki": wiki,
            "picked_up": picked.isoformat(),
            "sources": [{"outlet": it["outlet"], "url": it["link"], "headline": it["title"],
                         "host_url": "https://" + host} for host, it in outlets.items()],
        })
    return out
