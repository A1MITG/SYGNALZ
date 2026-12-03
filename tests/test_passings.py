"""Same-day passings detector: offline, with canned feeds and Wikipedia summaries."""
import json
from datetime import date, datetime, timezone

from app import memorial, passings

NOW = datetime(2026, 12, 3, 5, 0, tzinfo=timezone.utc)
TODAY = date(2026, 12, 3)


def feed(*rows):
    items = "".join(
        f'<item><title>{t} - {o}</title><link>https://news.google.com/r/{i}</link>'
        f'<pubDate>Wed, 02 Dec 2026 20:00:00 GMT</pubDate><source url="https://{h}">{o}</source></item>'
        for i, (t, o, h) in enumerate(rows))
    return f"<rss><channel>{items}</channel></rss>"


CAINE = [("Michael Caine, Oscar-winning actor, dies at 93", "NPR", "www.npr.org"),
         ("Michael Caine dies at 93", "CBS News", "cbsnews.com"),
         ("Michael Caine dead at 93", "Variety", "variety.com")]
WIKI = {"type": "standard", "description": "English actor",
        "extract": "Sir Michael Caine (born Maurice Joseph Micklewhite; 14 March 1933 \u2013 1 December 2026) was an English actor."}


def getter(feed_text, wiki=WIKI):
    def get(url):
        if "wikipedia" in url:
            if wiki is None:
                raise OSError("no page")
            return json.dumps(wiki)
        return feed_text
    return get


def test_headline_names():
    assert passings.name_in("Michael Caine, Oscar-winning actor, dies at 93") == "Michael Caine"
    assert passings.name_in("Obituary: Jane Q. Public, teacher") == "Jane Q. Public"
    assert passings.name_in("Markets fall as dollar dies down") == ""
    assert passings.name_in("Stocks slide") == ""


def test_three_outlets_plus_wikipedia_gives_a_candidate():
    out = passings.detect(getter(feed(*CAINE)), TODAY, NOW)
    assert [c["name"] for c in out] == ["Michael Caine"]
    c = out[0]
    assert c["born"] == 1933 and c["died"] == 2026 and c["auto"] is True and len(c["sources"]) == 3
    assert c["description"] == "English actor"


def test_two_outlets_is_not_enough():
    assert passings.detect(getter(feed(*CAINE[:2])), TODAY, NOW) == []


def test_same_outlet_repeated_counts_once():
    rows = [CAINE[0], CAINE[0], CAINE[1]]
    assert passings.detect(getter(feed(*rows)), TODAY, NOW) == []


def test_no_wikipedia_page_means_skipped():
    assert passings.detect(getter(feed(*CAINE), wiki=None), TODAY, NOW) == []


def test_us_date_format_and_died_on_wording():
    us = dict(WIKI, extract="Jane Doe (March 14, 1933 \u2013 December 1, 2026) was an actor.")
    assert passings.verify(us, TODAY) == (1933, 2026, "English actor")
    prose = dict(WIKI, extract="Jane Doe (born 1933) was an actor. She died on 2 December 2026.")
    assert passings.verify(prose, TODAY)[0] == 1933


def test_old_death_or_no_death_date_is_skipped():
    old = dict(WIKI, extract="He (born 1933) died on 1 June 2026.")
    assert passings.detect(getter(feed(*CAINE), old), TODAY, NOW) == []
    alive = dict(WIKI, extract="Sir Michael Caine (born 14 March 1933) is an English actor.")
    assert passings.detect(getter(feed(*CAINE), alive), TODAY, NOW) == []


def test_old_reports_ignored():
    stale = feed(*CAINE).replace("02 Dec 2026", "28 Nov 2026")
    assert passings.detect(getter(stale), TODAY, NOW) == []


def candidate():
    return passings.detect(getter(feed(*CAINE)), TODAY, NOW)


def test_candidate_passes_the_memorial_gate_on_test_only():
    cand = candidate()
    on = memorial.build(TODAY, {"entries": []}, auto=cand, allow_auto=True)
    assert on["active"] and on["people"][0]["name"] == "Michael Caine" and on["people"][0]["auto"]
    assert memorial.build(TODAY, {"entries": []}, auto=cand, allow_auto=False) == {"active": False}


def test_live_needs_confirmation_by_name():
    cand = candidate()
    cfg = {"entries": [], "confirmed": ["Michael Caine"]}
    assert memorial.build(TODAY, cfg, auto=cand, allow_auto=False)["active"] is True
    assert memorial.build(TODAY, {"entries": [], "confirmed": ["Someone Else"]}, auto=cand, allow_auto=False)["active"] is False


def test_hand_entry_is_not_repeated():
    hand = {"name": "Sir Michael Caine", "born": 1933, "died": 2026, "tribute": "Actor.", "start": "2026-12-03",
            "active": True, "sources": [{"outlet": "A", "url": "https://a.example/x", "headline": "Caine dies"},
                                        {"outlet": "B", "url": "https://b.example/y", "headline": "Michael Caine dies"}]}
    out = memorial.build(TODAY, {"entries": [hand]}, auto=candidate(), allow_auto=True)
    assert [p["name"] for p in out["people"]] == ["Sir Michael Caine"]


def test_runs_24_hours_from_pickup_not_to_midnight():
    cand = candidate()
    assert cand[0]["picked_up"].startswith("2026-12-02T20:00")
    inside = datetime(2026, 12, 3, 19, 59, tzinfo=timezone.utc)
    outside = datetime(2026, 12, 3, 20, 1, tzinfo=timezone.utc)
    assert memorial.build(cfg={"entries": []}, auto=cand, allow_auto=True, now=inside)["people"][0]["until"] == "2026-12-03T20:00:00Z"
    assert memorial.build(cfg={"entries": []}, auto=cand, allow_auto=True, now=outside) == {"active": False}
