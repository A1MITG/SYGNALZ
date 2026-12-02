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
body.paged .pager { background: var(--navy); }
/* Same top offset and same column on every page; the content starts at one height whatever its length. */
body.paged .mfp > .wrap { margin-block: 0; padding-top: clamp(32px, 15vh, 140px); padding-bottom: 40px; }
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
</style>
"""

SLUGS = ['/manifesto'] + [chapter_url(c) for c in CHAPTERS]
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
    document.addEventListener('pagechange', function (e) {
        count.textContent = String(e.detail + 1).padStart(2, '0') + ' / ' + String(titles.length).padStart(2, '0');
        try { history.replaceState(null, '', slugs[e.detail]); } catch (err) {}
    });
    var P = window.signalPager;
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
        body = ('\n<body>\n<span id="top"></span>\n' + NAV + '\n'
                + '<main class="pager mfp-stage" id="pager"><div class="mfp-bg" aria-hidden="true"><img src="/img/manifesto-bg.jpg" alt="" decoding="async"></div>'
                + '<div class="pager-track" id="pagerTrack">\n' + _pages_html() + '</div></main>\n'
                + _arrows(source_html) + '\n' + _pager_script(source_html) + '\n' + PAGE_SCRIPT % json.dumps(SLUGS) + '\n</body>\n</html>\n')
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
