"""Re-pick missing story pictures in a built command_center_data.json.

Used by the test site's light build, which reuses the live site's data: its
pictures came from the live code, so a change to the picture rules
(app/scraper/article_images.py) would otherwise not show on the test site
until a full build. Fills only items with no picture: every tile's stories,
the Featured Analysis cards and People Movers. Nothing else is touched.
"""
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.scraper.article_images import fill_missing_images  # noqa: E402


def story_items(data):
    """Every picture-carrying story dict in the built data, by section."""
    for key, value in data.items():
        if not key.startswith('_') and isinstance(value, dict):
            yield key, value.get('articles') or []
    yield '_features', data.get('_features') or []
    if isinstance(data.get('_featured'), dict):
        yield '_featured', [data['_featured']]
    yield '_movers', data.get('_movers') or []


def main(path):
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    p = Path(path)
    data = json.loads(p.read_text(encoding='utf-8'))
    items = [a for _, group in story_items(data) for a in group if isinstance(a, dict)]
    filled = fill_missing_images(items)
    for section, group in story_items(data):
        for a in group:
            if isinstance(a, dict):
                print(f"{section:14} {'PHOTO' if a.get('image') else 'none '}  "
                      f"{(a.get('title') or '')[:70]}  {a.get('image') or ''}")
    p.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print(f"Story pictures re-picked: {filled} gained one.")


if __name__ == '__main__':
    main(sys.argv[1])
