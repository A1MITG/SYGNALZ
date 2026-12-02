# app/scraper/article_images.py
"""Recover a photo for articles whose feed item carried none.

Some trade feeds ship no image at all (Business Insurance) or on only half
their items (Insurance Journal), which left the Insurance & Financial
Services tile on its vector for nearly every headline. The article page's own
og:image / twitter:image is the publisher's chosen picture for that story, so
it is read from there — but only for the handful of articles that actually
reach the Command Center, never the whole scrape.

A share image is not always a photo of the story: many publishers fall back
to a site-wide logo card. Those are rejected two ways — by name (logo,
default, placeholder...) and by repetition (the same url returned for two
different stories in one batch is a site default, whatever it is called).
A rejected image leaves the article without one, and the tile shows its
vector, which reads better than a masthead.

A picture named like a logo is kept only when its file name carries a name
from the headline ("gallagher-re-logo.jpg" for "Gallagher Re appoints ..."):
that is the story's own company picture, not the publisher's masthead. Ad
and tracking images are never used. When the share tags carry nothing usable,
the page's own featured picture is tried next (the JSON-LD primary image, then
WordPress's wp-post-image), and last a picture in the page that the publisher
hosts itself and whose file name names the headline's company or person.
Other body images, which include ads, are never used.

Set FETCH_ARTICLE_IMAGES=0 to skip the network entirely (tests, CI).

Set STORY_PHOTO_RULES=0 (an Actions variable) to switch the story-photo rules
above off and go back to the earlier check exactly: og:image only, anything
named like a logo or default dropped. Nothing else in the build changes.
"""
import asyncio
import logging
import os
import re
from collections import Counter

import aiohttp

logger = logging.getLogger(__name__)

_HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
# <head> is all that is needed; stop reading long before the article body.
_MAX_BYTES = 256 * 1024
_CONCURRENCY = 8
_TIMEOUT = aiohttp.ClientTimeout(total=10)
_RETRY_PAUSE = 2.0

_META_TAG = re.compile(r'<meta\b[^>]*>', re.I)
_ATTR = re.compile(r'([\w:-]+)\s*=\s*["\']([^"\']*)["\']')
_IMAGE_KEYS = ('og:image', 'og:image:url', 'og:image:secure_url', 'twitter:image', 'twitter:image:src')
# "-680x0-c-default" is a WordPress (Timber) resize suffix on a real photo,
# The Loadstar's, not a default card (2026-10-26).
_GENERIC = re.compile(r'logo|(?<!-c-)default|placeholder|favicon|site-?icon|cropped-|fallback|/social/', re.I)
# Always a site-wide card or an advert, whatever the headline says.
_NEVER = re.compile(r'placeholder|favicon|site-?icon|cropped-|fallback|/social/|'
                    r'doubleclick|googlesyndication|adservice|adserver|/ads?/', re.I)
_JSONLD = re.compile(r'<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>', re.I | re.S)
_STORY_TYPES = {'Article', 'NewsArticle', 'BlogPosting', 'ReportageNewsArticle', 'WebPage'}
_IMG_TAG = re.compile(r'<img\b[^>]*>', re.I)
_WORD = re.compile(r'[a-z0-9]+')
# Headline words that name nothing: roles, verbs and filler.
_COMMON = set('''
the and for with from into over after amid appoints appointed appoint names named
name hires hired hire joins joined join promotes promoted taps elevates adds new
head chief officer executive director president vice senior global group regional
leadership people moves move steps down retire retires resigns exits role ceo cfo
coo cto cio chro chair chairman chairwoman board member managing partner former
announces announced announcement company limited ltd inc plc corp news insurance
reinsurance business daily today report uk us india canada europe asia
'''.split())
# Feed images that are thumbnails rather than pictures: ET's B2B sites (ET GCC,
# HRWorld, Telecom, Manufacturing) send 100x100 crops in their feeds, while
# the article page's share image is 1200x627. Treated as no image, so the
# page's own is fetched; kept if the page has none.
_THUMBNAIL = re.compile(r'etb2bimg\.com/thumb/img-size-', re.I)

# url -> image or None, kept for the life of the process so the live API does
# not refetch the same pages on every request inside one cache window.
_seen = {}


def enabled():
    return os.environ.get('FETCH_ARTICLE_IMAGES', '1') != '0'


def story_rules_on():
    """The story-photo rules (rejection/story_image); off restores the old check."""
    return os.environ.get('STORY_PHOTO_RULES', '1').strip() != '0'


def share_image(html):
    """The page's og:image (or twitter:image), or None."""
    found = {}
    for tag in _META_TAG.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR.findall(tag)}
        key = (attrs.get('property') or attrs.get('name') or '').lower()
        if key in _IMAGE_KEYS and attrs.get('content', '').startswith('http'):
            found.setdefault(key, attrs['content'].strip())
    return next((found[k] for k in _IMAGE_KEYS if k in found), None)


def is_generic(image):
    """True for a site logo or default share card rather than a story photo."""
    return bool(_GENERIC.search(image or ''))


def names_in(title, publisher=''):
    """The words in a headline that can name a company or person."""
    skip = set(_WORD.findall((publisher or '').lower()))
    return {w for w in _WORD.findall((title or '').lower())
            if len(w) >= 4 and w not in _COMMON and w not in skip}


def _file_words(image):
    name = (image or '').split('?')[0].rstrip('/').rsplit('/', 1)[-1]
    return set(_WORD.findall(name.lower()))


def rejection(image, title='', publisher=''):
    """Why ``image`` is not this story's own picture, or None if it is.

    A logo-named picture passes only when its file name repeats a name from
    the headline (the company in the story); anything else named like a logo
    or default is the publisher's card. Ads and site icons never pass.
    """
    if not (image or '').startswith('http'):
        return 'no image'
    if _NEVER.search(image):
        return 'ad or site card'
    if _GENERIC.search(image):
        if title and _file_words(image) & names_in(title, publisher):
            return None
        return 'publisher logo or default card'
    return None


def _jsonld_images(html):
    """The page's JSON-LD primary image, then any Article image/thumbnail."""
    import json
    primary, other = [], []

    def walk(node):
        if isinstance(node, list):
            for n in node:
                walk(n)
        elif isinstance(node, dict):
            if str(node.get('@id', '')).endswith('#primaryimage'):
                url = node.get('url') or node.get('contentUrl')
                if isinstance(url, str):
                    primary.append(url)
            kind = node.get('@type')
            kinds = set(kind) if isinstance(kind, list) else {kind}
            # Only the story's own nodes: an Organization's image is its logo.
            for key in ('thumbnailUrl', 'image') if kinds & _STORY_TYPES else ():
                v = node.get(key)
                if isinstance(v, str):
                    other.append(v)
                elif isinstance(v, dict) and isinstance(v.get('url'), str):
                    other.append(v['url'])
            for v in node.values():
                if isinstance(v, (list, dict)):
                    walk(v)
    for block in _JSONLD.findall(html):
        try:
            walk(json.loads(block.strip()))
        except ValueError:
            continue
    return [u.strip() for u in primary + other if u.strip().startswith('http')]


def _featured_img(html):
    """WordPress's featured image for the post (class wp-post-image)."""
    for tag in _IMG_TAG.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR.findall(tag)}
        if 'wp-post-image' in attrs.get('class', '') and attrs.get('src', '').startswith('http'):
            return attrs['src'].strip()
    return None


def _named_body_imgs(html, title, publisher):
    """Pictures in the page whose file name names the headline's company or
    person and which the publisher hosts itself. Ads are served from ad
    networks, not from the publisher's own uploads, and are never named after
    the story, so both conditions together keep them out."""
    names = names_in(title, publisher)
    if not names or not publisher:
        return []
    lead = next((w for w in _WORD.findall((title or '').lower()) if w in names), None)
    found = []
    for tag in _IMG_TAG.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR.findall(tag)}
        src = (attrs.get('src') or attrs.get('data-src') or '').strip()
        if not src.startswith('http'):
            continue
        host = src.split('/')[2].lower().removeprefix('www.')
        if not (host == publisher or host.endswith('.' + publisher)):
            continue
        hits = _file_words(src) & names
        # The headline's subject (its first name-word, usually the company)
        # or two of its names (a person's first and last): one shared first
        # name alone ("peter") could be anyone's picture.
        if (lead and lead in hits) or len(hits) >= 2:
            found.append(src)
    return found


def story_image(html, title='', publisher=''):
    """(image, note): the first of the page's own pictures for this story that
    passes ``rejection``, or (None, why each candidate was turned down)."""
    candidates = ([share_image(html)] + _jsonld_images(html) + [_featured_img(html)]
                  + _named_body_imgs(html, title, publisher))
    notes = []
    for image in dict.fromkeys(c for c in candidates if c):
        why = rejection(image, title, publisher)
        if why is None:
            return image, None
        notes.append(f'{image} ({why})')
    return None, '; '.join(notes) or 'page has no image'


def is_thumbnail(image):
    """True for a feed's thumbnail crop, too small to show as a picture."""
    return bool(_THUMBNAIL.search(image or ''))


async def _read(session, sem, url):
    async with sem:
        async with session.get(url) as response:
            response.raise_for_status()
            return (await response.content.read(_MAX_BYTES)).decode('utf-8', errors='replace')


async def _fetch_one(session, sem, url, title=''):
    try:
        html = await _read(session, sem, url)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
        logger.info("No share image for %s: %s", url, e)
        return url, None
    if not story_rules_on():
        image = share_image(html)
        return url, None if is_generic(image) else image
    from urllib.parse import urlparse
    host = urlparse(url).netloc.lower().removeprefix('www.')
    image, why = story_image(html, title, host)
    if why == 'page has no image':
        # Some publishers (Reinsurance News, 2026-12-02) now and then serve a
        # stripped page with no image tags at all; the same article had its
        # picture in the next build. One more read after a pause.
        await asyncio.sleep(_RETRY_PAUSE)
        try:
            image, why = story_image(await _read(session, sem, url), title, host)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
            why = f'retry failed: {e}'
    if why:
        logger.info("No story picture for %s: %s", url, why)
    return url, image


async def _fetch_all(urls, titles=None):
    titles = titles or {}
    sem = asyncio.Semaphore(_CONCURRENCY)
    async with aiohttp.ClientSession(headers=_HEADERS, timeout=_TIMEOUT) as session:
        return await asyncio.gather(*(_fetch_one(session, sem, u, titles.get(u, ''))
                                      for u in urls))


def fill_missing_images(articles, fetch=None, resolve=None):
    """Give each article dict without an http image its page's share image.

    A Google News search link is first swapped for the publisher's own link
    (news_search.resolve_links), so the card links to the article and its
    photo can be read; one that cannot be resolved keeps its search link and
    gets no image. ``resolve`` is injectable for tests; with an injected
    ``fetch`` and no ``resolve``, links are left as they are.

    A feed thumbnail (is_thumbnail) counts as no image; it is kept when the
    page offers nothing better. Mutates ``articles`` in place and returns how
    many gained an image. ``fetch`` (urls -> [(url, image)]) is injectable
    for tests.
    """
    from .news_search import is_search_link, resolve_links
    if fetch is None:
        if not enabled():
            return 0
        # Titles are read at fetch time, after search links are resolved.
        fetch = lambda urls: asyncio.run(_fetch_all(
            urls, {a.get('url'): a.get('title', '') for a in articles}))
        resolve = resolve or resolve_links

    if resolve:
        found = resolve([a['url'] for a in articles if is_search_link(a.get('url'))])
        for a in articles:
            if a.get('url') in found:
                a['url'] = found[a['url']]
    # A news-search link opens a redirect page, whose share image is the
    # search engine's own card, not the story's.
    missing = [a for a in articles
               if a.get('url') and not is_search_link(a['url'])
               and (not (a.get('image') or '').startswith('http') or is_thumbnail(a.get('image')))]
    todo = sorted({a['url'] for a in missing} - _seen.keys())
    if todo:
        results = dict(fetch(todo))
        # One picture for several different stories is the site's default card.
        repeats = {img for img, n in Counter(i for i in results.values() if i).items() if n > 1}
        for url, image in results.items():
            if image in repeats:
                logger.info("No story picture for %s: %s is shared by other stories", url, image)
            _seen[url] = None if image in repeats else image

    filled = 0
    for a in missing:
        image = _seen.get(a['url'])
        if image:
            a['image'] = image
            filled += 1
    if missing:
        logger.info("Share images recovered for %d of %d imageless articles.",
                    filled, len(missing))
    return filled


def fill_signal_images(signals_data, articles_by_title):
    """Fill images for every raw article a Signal surfaces — the tiles, hero
    and featured builders all draw from these, so one pass serves all three."""
    titles = {a['title'] for s in signals_data.get('signals', [])
              for a in s.get('articles', [])}
    return fill_missing_images(
        [articles_by_title[t] for t in titles if t in articles_by_title])
