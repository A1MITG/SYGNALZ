"""In memoriam: off by default, shows only with the confirmation gate met."""
from datetime import date

from app import memorial

TODAY = date(2026, 12, 3)


def entry(**kw):
    e = {
        "name": "Sample Person", "born": 1930, "died": 2026, "tribute": "A life well lived.",
        "start": "2026-12-03", "active": True,
        "sources": [
            {"outlet": "A", "url": "https://a.example/x", "headline": "Sample Person dies"},
            {"outlet": "B", "url": "https://www.b.example/y", "headline": "Obituary: Sample Person"},
        ],
    }
    e.update(kw)
    return e


def run(*entries, **kw):
    return memorial.build(TODAY, {"min_sources": 2, "entries": list(entries)}, **kw)


def test_off_with_no_entries():
    assert memorial.build(TODAY, {"entries": []}) == {"active": False}


def test_shows_when_gate_met():
    out = run(entry())
    assert out["active"] and out["people"][0]["born"] == "1930" and out["banner"] == []


def test_life_shows_birth_and_death_year():
    assert memorial._life(run(entry())["people"][0]) == "1930\u20132026"


def test_needs_year_of_death():
    assert run(entry(died=None))["active"] is False


def test_needs_birth_year_and_tribute():
    assert run(entry(born=None))["active"] is False
    assert run(entry(tribute=""))["active"] is False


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
    assert memorial.build(TODAY, {"min_sources": 3, "entries": [entry()]})["active"] is False


def test_ticker_window_default_and_end():
    assert run(entry(start="2026-12-01"))["active"] is False
    assert run(entry(start="2026-12-02"))["active"] is True
    assert run(entry(start="2026-12-01", end="2026-12-04"))["active"] is True
    assert run(entry(start="2026-12-01", end="2026-12-02"))["active"] is False


def test_quote_needs_source_but_is_optional():
    assert run(entry(quote="A line.", quote_source=""))["active"] is False
    assert run(entry(quote="A line.", quote_source="A book"))["people"][0]["quote"] == "A line."


def test_banner_scrolls_everyone_flagged_and_expires_sooner():
    both = run(entry(name="Sample Person", banner=True, banner_until="2026-12-05"),
               entry(name="Other Person", banner=True, banner_until="2026-12-05",
                     sources=[{"outlet": "A", "url": "https://a.example/x", "headline": "Other Person dies"},
                              {"outlet": "B", "url": "https://b.example/y", "headline": "Other Person obituary"}]))
    assert len(both["people"]) == 2 and [b["name"] for b in both["banner"]] == ["Sample Person", "Other Person"]
    late = memorial.build(date(2026, 12, 4), {"entries": [entry(banner=True, banner_until="2026-12-03")]})
    assert late["active"] is True and late["banner"] == []


def test_placeholder_only_on_test_site():
    assert run(entry(placeholder=True), allow_placeholder=False)["active"] is False
    assert run(entry(placeholder=True), allow_placeholder=True)["people"][0]["placeholder"] is True


def test_page_escapes_and_lists_everyone():
    out = run(entry(name="Sample <b>Person", tribute="<script>x</script>"))
    assert out["active"] is False  # headline no longer names the person: gate holds
    page = memorial.render(run(entry(quote="Q", quote_source="S")))
    assert "Sample Person" in page and "1930\u20132026" in page and "<!--CARDS-->" not in page
    bad = entry(tribute="<script>x</script>")
    assert "<script>x" not in memorial.render(run(bad))


def test_checked_in_entries_meet_the_gate():
    cfg = memorial.load()
    for e in cfg["entries"]:
        if e.get("placeholder"):
            continue
        start = memorial._day(e["start"])
        assert memorial.check(e, int(cfg.get("min_sources") or 2), start, False, int(cfg.get("ticker_days") or 1)) == "", e["name"]


def test_name_is_carried_for_24_hours_then_drops():
    e = entry(start="2026-12-03")
    assert memorial.build(date(2026, 12, 3), {"entries": [e]})["active"] is True
    assert memorial.build(date(2026, 12, 4), {"entries": [e]})["active"] is True
    assert memorial.build(date(2026, 12, 5), {"entries": [e]}) == {"active": False}


def test_grid_fills_the_page_by_count():
    assert [memorial.grid(n) for n in (1, 2, 3, 4, 5, 6, 9, 10)] == [(1, 1), (2, 1), (3, 1), (2, 2), (3, 2), (3, 2), (3, 3), (4, 3)]


def test_page_has_grid_and_wikipedia_link():
    out = run(entry(wiki="https://en.wikipedia.org/wiki/Sample_Person"))
    page = memorial.render(out)
    assert "--cols:1;--rows:1" in page and 'href="https://en.wikipedia.org/wiki/Sample_Person"' in page
    assert "en.wikipedia.org/wiki/Sample_Person" in memorial.render(run(entry()))
