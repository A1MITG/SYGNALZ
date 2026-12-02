"""Re-render a built Today's Brief page with this branch's template.

The test site's light build takes the live site's brief.html, which is built by
the live code. This reads that page back into sections and renders it again
with the branch's brief.html template, so a brief layout change shows on the
test site without a news fetch. Content is untouched.

    python scripts/rerender_brief.py public/brief.html
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.analysis.brief import _env  # noqa: E402

SECTION = re.compile(r'<section[^>]*>\s*<h2>(.*?)(?:<span class="n">.*?</span>)?</h2>(.*?)</section>', re.S)
ITEM = re.compile(
    r'<li><a href="(.*?)"[^>]*>(.*?)</a> <span class="src">(.*?)</span>'
    r'(?:<br><span class="sum">(.*?)</span>)?</li>', re.S)


def parse(page):
    day = re.search(r'<h1>(.*?)</h1>', page, re.S)
    updated = re.search(r'Updated (\d\d:\d\d IST)', page)
    sections = []
    for name, body in SECTION.findall(page):
        name = html.unescape(re.sub(r'<[^>]+>', '', name)).strip()
        items = [{'url': html.unescape(u), 'title': html.unescape(t),
                  'source': html.unescape(s), 'summary': html.unescape(m or '')}
                 for u, t, s, m in ITEM.findall(body)]
        sections.append({'name': name, 'items': items})
    return (html.unescape(day.group(1)) if day else None,
            updated.group(1) if updated else None, sections)


def rerender(page):
    day, updated, sections = parse(page)
    if not sections:
        return page
    return _env.get_template('brief.html').render(
        sections=sections, day=day, updated=updated,
        total=sum(len(s['items']) for s in sections))


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_text(rerender(path.read_text(encoding='utf-8')), encoding='utf-8')
