"""In-memoriam banner: off by default, shows only with the confirmation gate met."""
from datetime import date

from app import memorial

TODAY = date(2026, 12, 3)


def entry(**kw):
    e = {
        "name": "Sample Person", "years": "1930 - 2026", "quote": "A line.", "quote_source": "A book",
        "start": "2026-12-01", "active": True,
        "sources": [
            {"outlet": "A", "url": "https://a.example/x", "headline": "Sample Person dies"},
            {"outlet": "B", "url": "https://www.b.example/y", "headline": "Obituary: Sample Person"},
        ],
    }
    e.update(kw)
    return e


def run(e, **kw):
    return memorial.build(TODAY, {"min_sources": 2, "entries": [e]}, **kw)


def test_off_with_no_entries():
    assert memorial.build(TODAY, {"entries": []}) == {"active": False}


def test_shows_when_gate_met():
    out = run(entry())
    assert out["active"] and out["name"] == "Sample Person" and len(out["sources"]) == 2


def test_not_switched_on_stays_off():
    assert run(entry(active=False))["active"] is False


def test_one_report_is_not_enough():
    e = entry()
    e["sources"] = e["sources"][:1]
    assert run(e)["active"] is False


def test_same_outlet_twice_counts_once():
    e = entry()
    e["sources"][1]["url"] = "https://a.example/other"
    assert run(e)["active"] is False


def test_headline_must_name_person():
    e = entry()
    e["sources"][1]["headline"] = "Markets fall"
    assert run(e)["active"] is False


def test_http_link_rejected():
    e = entry()
    e["sources"][0]["url"] = "http://a.example/x"
    assert run(e)["active"] is False


def test_min_sources_is_config():
    e = entry()
    assert memorial.build(TODAY, {"min_sources": 3, "entries": [e]})["active"] is False


def test_expires_after_end_default_three_days():
    assert run(entry(start="2026-11-28"))["active"] is False
    assert run(entry(start="2026-12-01", end="2026-12-02"))["active"] is False


def test_needs_sourced_quote():
    assert run(entry(quote_source=""))["active"] is False


def test_placeholder_only_on_test_site():
    assert run(entry(placeholder=True), allow_placeholder=False)["active"] is False
    assert run(entry(placeholder=True), allow_placeholder=True)["placeholder"] is True


def test_checked_in_entries_meet_the_gate():
    cfg = memorial.load()
    for e in cfg["entries"]:
        if e.get("placeholder"):
            continue
        start = memorial._day(e["start"])
        assert memorial.check(e, int(cfg.get("min_sources") or 2), start) == "", e["name"]
