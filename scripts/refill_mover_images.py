"""Re-pick missing People Movers pictures in a built command_center_data.json.

Used by the test site's light build, which reuses the live site's data: the
movers' pictures there came from the live code, so a change to the picture
rules (app/scraper/article_images.py) would otherwise not show on the test
site until a full build.
"""
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.scraper.article_images import fill_missing_images  # noqa: E402


def main(path):
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    p = Path(path)
    data = json.loads(p.read_text(encoding='utf-8'))
    movers = data.get('_movers') or []
    filled = fill_missing_images(movers)
    for m in movers:
        print(f"{'PHOTO' if m.get('image') else 'none '}  {m.get('title')}  {m.get('image') or ''}")
    p.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print(f"People Movers pictures re-picked: {filled} gained one.")


if __name__ == '__main__':
    main(sys.argv[1])
