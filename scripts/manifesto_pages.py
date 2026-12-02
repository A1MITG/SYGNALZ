"""The Builder's Manifesto as pages: /manifesto and /manifesto/<chapter>.

    python scripts/manifesto_pages.py   # write public/manifesto.html and public/manifesto/*.html

The intro (Hands-on / Hands-off / Hands-on again) and an index of the four
chapters sit on /manifesto, and the same block is the Manifesto section of
the main page (#manifesto), so both read alike. Each chapter has its own
page with previous / next links. The text lives in app/manifesto.py; the
pages reuse the main page's <head> (its styles), so they cannot drift from it.
Pure page work: no data, no network, safe to run without a full build.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.manifesto import CHAPTERS, CLOSE  # noqa: E402

SOURCE = ROOT / 'app' / 'static' / 'command_center_source.html'
PUBLIC = ROOT / 'public'
SITE = 'https://news-letter-cxo.vercel.app'


def chapter_url(c):
    return f"/manifesto/{c['slug']}"


def intro_section(img_prefix):
    """The Manifesto section of the main page and the top of /manifesto."""
    items = "\n".join(
        f'            <li><a class="mf-index-item" href="{chapter_url(c)}">'
        f'<span class="mf-index-num">{c["num"]}</span>'
        f'<span class="mf-index-label">{c["label"]}</span>'
        f'<span class="mf-index-lead">{c["lead"]}</span>'
        f'<span class="mf-index-go" aria-hidden="true">&rarr;</span></a></li>'
        for c in CHAPTERS)
    return f'''<section class="manifesto" id="manifesto">
    <div class="mf-hero">
        <img class="manifesto-bg" src="{img_prefix}manifesto-bg.jpg" alt="" loading="lazy" decoding="async">
        <div class="wrap">
            <p class="mf-eyebrow"><span class="sec-ic" aria-hidden="true">✍️</span>The Builder&rsquo;s Manifesto</p>
            <h2 class="mf-title">Hands-on.<br><span class="away">Hands-off.</span><br>Hands-on again.</h2>
        </div>
    </div>
    <div class="wrap mf-body">
        <ol class="mf-index" aria-label="The four chapters of the Manifesto">
{items}
        </ol>
    </div>
</section>

'''


# The nav here is the main page's, without the ticker (which the main page's
# script fills): the logo goes home, and the links name the other pages.
NAV = '''<div class="nav-wrap" id="navWrap">
    <nav class="nav">
        <a class="nav-left" href="/" aria-label="SIGNAL home" style="text-decoration:none">
            <svg viewBox="0 0 120 120" aria-hidden="true">
                <path d="M 82 42 A 22 22 0 1 0 60 64" fill="none" stroke="#f5a623" stroke-width="13"/>
                <path d="M 60 56 A 22 22 0 1 1 38 78" fill="none" stroke="#f5a623" stroke-width="13"/>
                <rect x="54" y="54" width="12" height="12" fill="#2f6fed"/>
            </svg>
            <span class="word">SIGNAL</span>
        </a>
        <div class="nav-center"></div>
        <div class="nav-right">
            <a class="link" href="/brief">Today's Brief</a>
            <a class="link" href="/manifesto">Manifesto</a>
            <a class="link" href="/#founder">About the Builder</a>
        </div>
    </nav>
</div>
'''


def _head(source_html, title, path, description):
    head = source_html[:source_html.index('</head>') + len('</head>')]
    url = SITE + path
    head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', head, count=1, flags=re.S)
    head = head.replace(f'<link rel="canonical" href="{SITE}/">', f'<link rel="canonical" href="{url}">')
    head = head.replace(f'<meta property="og:url" content="{SITE}/">', f'<meta property="og:url" content="{url}">')
    head = head.replace('<meta property="og:title" content="SIGNAL — Know What Matters">',
                        f'<meta property="og:title" content="{title}">')
    return head.replace('<meta name="description" content="Signals from everywhere. Multiple lenses. One intelligent brief.">',
                        f'<meta name="description" content="{description}">')


def _chrome_top(source_html):
    """The in-memoriam banner, world clocks and archive strip, exactly as the main page has them."""
    a = source_html.index('<div class="memorial"')
    b = source_html.index('\n', a)
    memorial = source_html[a:b]
    c = source_html.index('<div class="wc-line"')
    d = source_html.index('<div class="flyout"')
    return memorial, source_html[c:d] + '<div id="lastUpdate" hidden></div>\n'


def _chrome_script(source_html):
    """The main page's own code for the banner, clocks and archive strip, plus the data they read."""
    a = source_html.index("    // ---------- World-time line")
    b = source_html.index("    // ---------- Live data load")
    return ('<script>\n(function () {\n' + source_html[a:b]
            + """    fetch('/command_center_data.json').then(r => r.ok ? r.json() : null).then(d => {
        if (d && d._meta) { worldTime.setMeta(d._meta); showArchiveStrip(d._meta); }
    }).catch(() => {});
})();
</script>""")


def _arrows(source_html):
    """The floating up / down buttons, exactly as the main page has them."""
    a = source_html.index('<a class="to-top"')
    return source_html[a:source_html.index('<span id="page-end"></span>') + len('<span id="page-end"></span>')]


def _page(source_html, title, path, description, body):
    return (_head(source_html, title, path, description)
            + '\n<body>\n<span id="top"></span>\n' + NAV + '\n' + body + '\n' + _arrows(source_html) + '\n</body>\n</html>\n')


EXTRA_CSS = """<style>
/* The Manifesto as five identical pages (2 Dec 2026): the same frame on every page, so
   number, label and text sit at the same place and width as you move through. */
body { background: var(--navy); }
.mfp-stage { position: relative; background: var(--navy); }
.mfp-bg { position: absolute; inset: 0; z-index: 0; pointer-events: none; }
.mfp-bg img { width: 100%; height: 100%; object-fit: cover; object-position: 68% 50%; opacity: .55; }
.mfp-bg::after { content: ''; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(11,21,36,.88) 0%, rgba(11,21,36,.55) 45%, rgba(11,21,36,.25) 100%); }
.pager-track { position: relative; z-index: 1; }
.mfp { color: #fff; }
.mfp > .wrap { max-width: 1240px; padding-top: 56px; padding-bottom: 56px; }
.mfp-grid { display: grid; grid-template-columns: 180px minmax(0, 1fr); gap: 40px; align-items: start; }
.mfp .mf-num b { font-size: 44px; }
.mfp .mf-title { font-size: clamp(36px, 7vh, 60px); }
.mfp .mf-text p { max-width: 44em; font-size: clamp(17px, 2.5vh, 22px); }
.mfp .mf-text .mf-lead { font-size: clamp(28px, 4.8vh, 42px); }
.mfp .mf-text .mf-quote { font-size: clamp(22px, 3.4vh, 30px); }
.mfp .mf-text .mf-words { font-size: clamp(24px, 3.6vh, 32px); }
.mfp .mf-flow { flex-wrap: nowrap; gap: 8px; }
.mfp .mf-flow li { flex: none; }
.mfp .mf-flow .step { font-size: 11.5px; padding: 8px 12px; white-space: nowrap; }
.mfp .mf-close { margin-top: 28px; padding-top: 28px; }
.mfp-count { position: fixed; left: max(20px, env(safe-area-inset-left)); bottom: max(18px, env(safe-area-inset-bottom)); z-index: 60; font: 11px var(--mono); letter-spacing: .16em; color: rgba(255,255,255,.55); }
body.paged { background: var(--navy); }
body.paged .memorial { flex: none; }
body.paged .pager { background: var(--navy); }
/* Same top offset and same column on every page; the content starts at one height whatever its length. */
body.paged .pg-rail button::before { border-color: rgba(255,255,255,.5); }
body.paged .pg-rail button[aria-current="true"]::before { background: #9fc1ff; border-color: #9fc1ff; }
@media (max-width: 860px) {
    .mfp-grid { grid-template-columns: 1fr; gap: 14px; }
    .mfp > .wrap { padding: 32px 20px; }
    .mfp .mf-title { font-size: 38px; }
    .mfp .mf-flow { flex-wrap: wrap; }
    .mfp-count { display: none; }
}
@media print { .mfp-count { display: none; } }

/* One story, five chapters (2 Dec 2026): a thread along the foot joins the chapters, past ones lit,
   and every page ends by pointing to the next. Content sits in the middle of the page, not hard under the nav. */
.mfp-thread { position: fixed; left: 50%; bottom: max(16px, env(safe-area-inset-bottom)); transform: translateX(-50%); z-index: 60; display: flex; align-items: center; gap: 0; padding: 8px 16px; border-radius: 999px; background: rgba(11,21,36,.72); backdrop-filter: blur(6px); border: 1px solid rgba(255,255,255,.12); }
.mfp-thread a { display: flex; align-items: center; gap: 8px; color: rgba(255,255,255,.5); font: 11px var(--mono); letter-spacing: .14em; text-decoration: none; padding: 4px 2px; }
.mfp-thread a i { width: 9px; height: 9px; border-radius: 50%; border: 1.5px solid currentColor; flex: none; transition: all .3s; }
.mfp-thread a span { max-width: 0; overflow: hidden; white-space: nowrap; opacity: 0; transition: max-width .35s, opacity .3s; }
.mfp-thread a.on { color: #cfe0ff; }
.mfp-thread a.on i { background: #9fc1ff; border-color: #9fc1ff; box-shadow: 0 0 0 4px rgba(159,193,255,.18); }
.mfp-thread a.on span { max-width: 190px; opacity: 1; }
.mfp-thread a.past { color: #9fc1ff; }
.mfp-thread a.past i { background: #9fc1ff; }
.mfp-thread b { display: block; width: 26px; height: 1.5px; margin: 0 8px; background: rgba(255,255,255,.22); transition: background .3s; }
.mfp-thread b.past { background: #9fc1ff; }
.mfp-next { display: inline-flex; align-items: center; gap: 10px; margin-top: 26px; color: #9fc1ff; font: 12px var(--mono); letter-spacing: .16em; text-transform: uppercase; text-decoration: none; border-bottom: 1px solid rgba(159,193,255,.35); padding-bottom: 4px; }
.mfp-next:hover { color: #fff; border-color: #fff; }
.mfp-intro-next { display: flex; width: fit-content; margin-left: 220px; }
body.paged .pg.mfp > .wrap { opacity: .3; transform: translateY(16px); transition: opacity .6s ease, transform .6s ease; }
body.paged .pg.mfp.cur > .wrap { opacity: 1; transform: none; }
body.paged .mfp > .wrap { margin-block: auto; padding-top: clamp(24px, 6vh, 80px); padding-bottom: clamp(70px, 10vh, 100px); }
body.paged .mfp { display: flex; }
body.paged .mfp > .wrap { width: 100%; }
@media (max-width: 860px) { .mfp-thread { display: none; } .mfp-intro-next { margin-left: 0; } body.paged .pg.mfp > .wrap { opacity: 1; transform: none; } }
@media print { .mfp-thread { display: none; } }
</style>
"""

SLUGS = ['/manifesto'] + [chapter_url(c) for c in CHAPTERS]
NAMES = ['Hands-on', 'Who I am', "What I\u2019m building", 'Where I am', "What\u2019s next"]
INTRO_TITLE = 'Hands-on. Hands-off. Hands-on again.'


def _pages_html():
    intro = f'''<section class="pg mfp" id="manifesto" data-title="{INTRO_TITLE}">
    <div class="wrap">
        <div class="mfp-grid">
            <div class="mf-num"><b>00</b>The Builder&rsquo;s Manifesto</div>
            <h1 class="mf-title">Hands-on.<br><span class="away">Hands-off.</span><br>Hands-on again.</h1>
        </div>
    </div>
</section>
'''
    out = [intro]
    for i, c in enumerate(CHAPTERS):
        close = f'\n            {CLOSE}' if i == len(CHAPTERS) - 1 else ''
        label = c['label'].replace('&rsquo;', '\u2019')
        out.append(f'''<section class="pg mfp" id="{c["slug"]}" data-title="{c["num"]} &middot; {c["label"]}">
    <div class="wrap">
        <div class="mfp-grid">
            <div class="mf-num"><b>{c["num"]}</b>{c["label"]}</div>
            <div>
                <div class="mf-text">
{c["body"].strip()}
                </div>{close}
            </div>
        </div>
    </div>
</section>
''')
    return ''.join(out)


def _pager_script(source_html):
    a = source_html.index('<script>\n// Pager (2 Dec 2026)')
    return source_html[a:source_html.index('</script>', a) + len('</script>')]


PAGE_SCRIPT = """<script>
// Five pages, one address each: /manifesto and /manifesto/<chapter>. Opening a chapter's
// address starts on its page, and moving between pages keeps the address in step.
(function () {
    var slugs = %s, titles = document.querySelectorAll('.pg');
    var path = location.pathname.replace(/\\/+$/, '').replace(/\\.html$/, '');
    var start = Math.max(0, slugs.indexOf(path));
    var count = document.createElement('div');
    count.className = 'mfp-count';
    document.body.appendChild(count);
    var names = %s, P = window.signalPager;
    // The thread along the foot: one node per chapter, past ones lit, the current one named.
    var thread = document.createElement('nav');
    thread.className = 'mfp-thread';
    thread.setAttribute('aria-label', 'Manifesto chapters');
    names.forEach(function (n, i) {
        if (i) { var b = document.createElement('b'); thread.appendChild(b); }
        var a = document.createElement('a');
        a.href = slugs[i];
        a.innerHTML = '<i></i><span>' + n + '</span>';
        a.addEventListener('click', function (ev) { if (P && P.paged) { ev.preventDefault(); P.go(i); } });
        thread.appendChild(a);
    });
    document.body.appendChild(thread);
    // Every page ends by pointing to the next one, so the five read as one story.
    titles.forEach(function (pg, i) {
        if (i >= titles.length - 1) return;
        var a = document.createElement('a');
        a.className = 'mfp-next' + (i ? '' : ' mfp-intro-next');
        a.href = slugs[i + 1];
        a.textContent = 'Next \u00b7 ' + names[i + 1] + ' \u2192';
        a.addEventListener('click', function (ev) { if (P && P.paged) { ev.preventDefault(); P.go(i + 1); } });
        var host = pg.querySelector('.mf-text') || pg.querySelector('.mfp-grid');
        host.parentNode.insertBefore(a, host.nextSibling);
    });
    function mark(i) {
        titles.forEach(function (pg, k) { pg.classList.toggle('cur', k === i); });
        thread.querySelectorAll('a').forEach(function (a, k) { a.classList.toggle('on', k === i); a.classList.toggle('past', k < i); });
        thread.querySelectorAll('b').forEach(function (b, k) { b.classList.toggle('past', k < i); });
    }
    document.addEventListener('pagechange', function (e) {
        count.textContent = String(e.detail + 1).padStart(2, '0') + ' / ' + String(titles.length).padStart(2, '0');
        mark(e.detail);
        try { history.replaceState(null, '', slugs[e.detail]); } catch (err) {}
    });
    mark(start);
    if (P) {
        if (P.paged) P.go(start);
        else { P.go(start); if (start) titles[start].scrollIntoView(); }
    }
})();
</script>"""


def render_pages(source_html):
    """{relative path under public/: page html}: the same five-page document at every address."""
    import json
    desc = "The Builder's Manifesto: Hands-on. Hands-off. Hands-on again."
    pages = {}
    for rel, path, title in [('manifesto.html', '/manifesto', "The Builder's Manifesto \u2014 SIGNAL")] + [
            (f"manifesto/{c['slug']}.html", chapter_url(c),
             f"{c['num']} {c['label'].replace('&rsquo;', chr(8217))} \u2014 The Builder's Manifesto \u2014 SIGNAL") for c in CHAPTERS]:
        head = _head(source_html, title, path, desc).replace('</head>', EXTRA_CSS + '</head>', 1)
        memorial, strips = _chrome_top(source_html)
        body = ('\n<body>\n' + memorial + '\n<span id="top"></span>\n' + NAV + '\n' + strips
                + '<main class="pager mfp-stage" id="pager"><div class="mfp-bg" aria-hidden="true"><img src="/img/manifesto-bg.jpg" alt="" decoding="async"></div>'
                + '<div class="pager-track" id="pagerTrack">\n' + _pages_html() + '</div></main>\n'
                + _arrows(source_html) + '\n' + _pager_script(source_html) + '\n' + _chrome_script(source_html) + '\n' + PAGE_SCRIPT % (json.dumps(SLUGS), json.dumps(NAMES)) + '\n</body>\n</html>\n')
        pages[rel] = head + body
    return pages


def main():
    src = SOURCE.read_text(encoding='utf-8')
    for rel, html in render_pages(src).items():
        out = PUBLIC / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding='utf-8')
        print('wrote', out.relative_to(ROOT))


if __name__ == '__main__':
    main()
