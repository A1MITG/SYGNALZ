"""Share-image recovery for feed items that carried no picture (offline)."""
from app.scraper import article_images as ai


def setup_function(_):
    ai._seen.clear()


def test_reads_og_image_in_either_attribute_order():
    html = ('<meta content="https://x.com/a.jpg" property="og:image" />'
            '<meta name="twitter:image" content="https://x.com/b.jpg">')
    assert ai.share_image(html) == 'https://x.com/a.jpg'


def test_falls_back_to_twitter_image():
    assert ai.share_image('<meta name="twitter:image" content="https://x.com/b.jpg">') \
        == 'https://x.com/b.jpg'


def test_publisher_logo_cards_are_generic():
    # The two real defaults that left the Insurance tile imageless.
    assert ai.is_generic('https://www.insurancejournal.com/img/social/opengraph/ij-social-default-1200x630.png')
    assert ai.is_generic('https://www.businessinsurance.com/wp-content/uploads/2023/03/cropped-BI-square-blue.png')
    assert not ai.is_generic('https://www.businessinsurance.com/wp-content/uploads/2026/09/Chubb-2.jpg')
    # The Loadstar's resized photos end in "-c-default"; they are story photos.
    assert not ai.is_generic('https://theloadstar.com/wp-content/uploads/32d57403416e8cfc09cfe872bbc9efbe-680x0-c-default.png')


def test_fills_only_missing_and_drops_images_shared_across_stories():
    articles = [
        {'url': 'https://p/1', 'image': ''},
        {'url': 'https://p/2', 'image': None},
        {'url': 'https://p/3'},
        {'url': 'https://p/4', 'image': 'https://feed/own.jpg'},
    ]
    served = {'https://p/1': 'https://p/story1.jpg',
              'https://p/2': 'https://p/masthead.png',
              'https://p/3': 'https://p/masthead.png'}
    asked = []

    def fetch(urls):
        asked.extend(urls)
        return [(u, served[u]) for u in urls]

    assert ai.fill_missing_images(articles, fetch=fetch) == 1
    assert sorted(asked) == ['https://p/1', 'https://p/2', 'https://p/3']
    assert articles[0]['image'] == 'https://p/story1.jpg'
    assert not articles[1]['image'] and 'image' not in articles[2]
    assert articles[3]['image'] == 'https://feed/own.jpg'


def test_a_feed_thumbnail_is_replaced_by_the_page_picture():
    """ET GCC's feed sends 100x100 crops; the page's share image is 1200x627."""
    thumb = 'https://etimg.etb2bimg.com/thumb/img-size-939740/134435247.cms'
    full = ('https://etimg.etb2bimg.com/thumb/msid-134435247,imgsize-939740,width-1200,'
            'height=627,overlay-etgcc/news/syneos.jpg')
    assert ai.is_thumbnail(thumb) and not ai.is_thumbnail(full)
    articles = [{'url': 'https://gcc.example/syneos', 'image': thumb},
                {'url': 'https://gcc.example/other', 'image': thumb.replace('134435247', '134435248')}]
    served = {'https://gcc.example/syneos': full, 'https://gcc.example/other': None}
    assert ai.fill_missing_images(articles, fetch=lambda urls: [(u, served[u]) for u in urls]) == 1
    assert articles[0]['image'] == full
    assert articles[1]['image'].endswith('134435248.cms')   # nothing better: the thumbnail stays


def test_disabled_by_env_never_touches_the_network(monkeypatch):
    monkeypatch.setenv('FETCH_ARTICLE_IMAGES', '0')
    assert ai.fill_missing_images([{'url': 'https://p/1'}]) == 0


# People Movers / Reinsurance News (Amit, 2026-12-02): the story's own picture,
# never the publisher's card, an ad, or a picture of something else.
GALLAGHER = "Gallagher Re appoints Peter O'Donnell as Head of Facultative for Canada"


def test_a_company_logo_named_in_the_headline_is_the_story_picture():
    img = 'https://www.reinsurancene.ws/wp-content/uploads/2023/05/gallagher-re-logo.jpg'
    assert ai.rejection(img, GALLAGHER, 'reinsurancene.ws') is None
    # The same file under an unrelated headline is not this story's picture.
    assert ai.rejection(img, 'Crawford hires Peter Farrelly as COO, UK & Ireland',
                        'reinsurancene.ws') is not None


def test_the_publisher_own_logo_and_ads_never_pass():
    assert ai.rejection('https://www.reinsurancene.ws/wp-content/uploads/rn-logo.png',
                        GALLAGHER, 'reinsurancene.ws')
    assert ai.rejection('https://www.reinsurancene.ws/wp-content/uploads/reinsurance-news-logo.png',
                        'Reinsurance News names new editor', 'reinsurancene.ws')
    assert ai.rejection('https://securepubads.g.doubleclick.net/gallagher.jpg', GALLAGHER)
    assert ai.rejection('https://x.com/wp-content/uploads/cropped-gallagher-icon.png', GALLAGHER)
    assert ai.rejection('https://x.com/img/default-share.png', GALLAGHER)


def test_featured_picture_is_used_when_the_share_tag_is_a_masthead():
    html = ('<meta property="og:image" content="https://rn.ws/uploads/rn-default-logo.png">'
            '<script type="application/ld+json">{"@graph":['
            '{"@type":"Organization","image":{"url":"https://rn.ws/uploads/rn-square.png"}},'
            '{"@type":"ImageObject","@id":"https://rn.ws/story/#primaryimage",'
            '"url":"https://rn.ws/uploads/2026/12/Crawford-and-Company.jpg"}]}</script>'
            '<img src="https://ads.example/ads/banner.gif">')
    image, why = ai.story_image(html, 'Crawford hires Peter Farrelly as COO', 'rn.ws')
    assert image == 'https://rn.ws/uploads/2026/12/Crawford-and-Company.jpg' and why is None


def test_wordpress_featured_image_and_no_other_body_images():
    html = ('<img src="https://ads.example/ads/a.jpg" class="ad">'
            '<img class="attachment-large wp-post-image" src="https://rn.ws/u/peter-odonnell.jpg">')
    assert ai.story_image(html, GALLAGHER)[0] == 'https://rn.ws/u/peter-odonnell.jpg'
    image, why = ai.story_image('<img src="https://rn.ws/u/other.jpg">', GALLAGHER)
    assert image is None and why == 'page has no image'


def test_switch_off_restores_the_old_check(monkeypatch):
    """STORY_PHOTO_RULES=0: og:image only, logo-named pictures dropped."""
    import asyncio

    class Resp:
        def __init__(self, html): self.content = self; self._h = html.encode()
        async def read(self, n): return self._h
        def raise_for_status(self): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass

    html = ('<meta property="og:image" content="https://rn.ws/u/gallagher-re-logo.jpg">'
            '<img class="wp-post-image" src="https://rn.ws/u/peter.jpg">')
    session = type('S', (), {'get': lambda self, url: Resp(html)})()

    def run():
        return asyncio.run(ai._fetch_one(session, asyncio.Semaphore(1), 'https://rn.ws/s', GALLAGHER))

    monkeypatch.setenv('STORY_PHOTO_RULES', '0')
    assert run() == ('https://rn.ws/s', None)
    monkeypatch.setenv('STORY_PHOTO_RULES', '1')
    assert run() == ('https://rn.ws/s', 'https://rn.ws/u/gallagher-re-logo.jpg')


def test_a_body_picture_counts_only_if_self_hosted_and_named_for_the_story():
    """Crawford's page had no share or featured tag (2026-12-02 test build)."""
    title = 'Crawford hires Peter Farrelly as Chief Operating Officer, UK & Ireland'
    html = ('<img src="https://ads.example.net/crawford-promo.jpg">'
            '<img src="https://www.reinsurancene.ws/wp-content/uploads/sidebar-event.jpg">'
            '<img src="https://www.reinsurancene.ws/wp-content/uploads/2019/02/crawford-logo.png">')
    image, why = ai.story_image(html, title, 'reinsurancene.ws')
    assert image == 'https://www.reinsurancene.ws/wp-content/uploads/2019/02/crawford-logo.png'
    # Nothing named for the story: no picture at all, never a random body image.
    assert ai.story_image(html, GALLAGHER, 'reinsurancene.ws')[0] is None
    # Another Peter's picture is not this story's; the person's own is.
    other = '<img src="https://www.reinsurancene.ws/wp-content/uploads/peter-smith.jpg">'
    own = '<img src="https://www.reinsurancene.ws/wp-content/uploads/peter-farrelly.jpg">'
    assert ai.story_image(other, title, 'reinsurancene.ws')[0] is None
    assert ai.story_image(own, title, 'reinsurancene.ws')[0].endswith('peter-farrelly.jpg')


def test_a_stripped_page_is_read_once_more(monkeypatch):
    """Reinsurance News served Gallagher's page without image tags in one build
    and with them in the next: a page with no image at all is re-read once."""
    import asyncio
    monkeypatch.setattr(ai, '_RETRY_PAUSE', 0)
    pages = ['<html></html>',
             '<meta property="og:image" content="https://rn.ws/u/gallagher-re-logo.png">']
    calls = []

    async def read(session, sem, url):
        calls.append(url)
        return pages[len(calls) - 1]
    monkeypatch.setattr(ai, '_read', read)
    got = asyncio.run(ai._fetch_one(None, None, 'https://rn.ws/s', GALLAGHER))
    assert got == ('https://rn.ws/s', 'https://rn.ws/u/gallagher-re-logo.png') and len(calls) == 2
