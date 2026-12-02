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


def _chapter_body(i):
    c = CHAPTERS[i]
    prev_c = CHAPTERS[i - 1] if i > 0 else None
    next_c = CHAPTERS[i + 1] if i + 1 < len(CHAPTERS) else None
    prev_link = (f'<a class="mf-pager-link" href="{chapter_url(prev_c)}"><span class="mf-pager-dir">&larr; Previous</span>'
                 f'<span class="mf-pager-name">{prev_c["num"]} &middot; {prev_c["label"]}</span></a>'
                 if prev_c else
                 '<a class="mf-pager-link" href="/manifesto"><span class="mf-pager-dir">&larr; Back</span>'
                 '<span class="mf-pager-name">Hands-on. Hands-off. Hands-on again.</span></a>')
    next_link = (f'<a class="mf-pager-link next" href="{chapter_url(next_c)}"><span class="mf-pager-dir">Next &rarr;</span>'
                 f'<span class="mf-pager-name">{next_c["num"]} &middot; {next_c["label"]}</span></a>'
                 if next_c else
                 '<a class="mf-pager-link next" href="/#founder"><span class="mf-pager-dir">Next &rarr;</span>'
                 '<span class="mf-pager-name">About the Builder</span></a>')
    close = f'\n        {CLOSE}' if not next_c else ''
    return f'''<section class="manifesto mf-page" id="manifesto">
    <div class="mf-page-bg" aria-hidden="true"><img class="manifesto-bg" src="/img/manifesto-bg.jpg" alt="" decoding="async"></div>
    <div class="wrap mf-body">
        <p class="mf-crumbs"><a href="/manifesto">The Builder&rsquo;s Manifesto</a><span aria-hidden="true"> / </span>Chapter {c["num"]} of {len(CHAPTERS):02d}</p>
        <article class="mf-chapter">
            <div class="mf-num"><b>{c["num"]}</b>{c["label"]}</div>
            <div class="mf-text">
{c["body"].strip()}
            </div>
        </article>{close}
        <nav class="mf-pager" aria-label="Manifesto chapters">
            {prev_link}
            {next_link}
        </nav>
    </div>
</section>
'''


def render_pages(source_html):
    """{relative path under public/: page html}."""
    desc = "The Builder's Manifesto: Hands-on. Hands-off. Hands-on again."
    pages = {'manifesto.html': _page(
        source_html, "The Builder's Manifesto — SIGNAL", '/manifesto', desc,
        intro_section('/img/').replace('<section class="manifesto" id="manifesto">',
                                       '<section class="manifesto mf-intro-page" id="manifesto">'))}
    for i, c in enumerate(CHAPTERS):
        pages[f"manifesto/{c['slug']}.html"] = _page(
            source_html, f"{c['num']} {re.sub('&rsquo;', chr(8217), c['label'])} — The Builder's Manifesto — SIGNAL",
            chapter_url(c), f"The Builder's Manifesto, chapter {c['num']}: {re.sub('&rsquo;', chr(8217), c['label'])}.",
            _chapter_body(i))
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
