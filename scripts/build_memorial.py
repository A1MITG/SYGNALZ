"""Write public/memorial.json (the in-memoriam banner, or {"active": false}).

    python scripts/build_memorial.py

Never fails the build: any error leaves the banner off.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import memorial  # noqa: E402


def main():
    try:
        data = memorial.build()
    except Exception as exc:  # a bad config must never take the site down
        print(f"memorial: config error, banner off: {exc}")
        data = dict(memorial.OFF)
    out = ROOT / "public" / "memorial.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print("memorial:", "showing " + data["name"] if data["active"] else "off")


if __name__ == "__main__":
    main()
