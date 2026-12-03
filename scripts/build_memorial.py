"""Write public/memorial.json and public/memorial.html (the In memoriam section).

    python scripts/build_memorial.py

With nobody active both files are removed, so the section disappears.
Never fails the build: any error leaves the section off.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import memorial  # noqa: E402

PUBLIC = ROOT / "public"


def main():
    try:
        data = memorial.build()
        page = memorial.render(data) if data["active"] else None
    except Exception as exc:  # a bad config must never take the site down
        print(f"memorial: config error, section off: {exc}")
        data, page = dict(memorial.OFF), None
    PUBLIC.mkdir(exist_ok=True)
    (PUBLIC / "memorial.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    html_out = PUBLIC / "memorial.html"
    if page:
        html_out.write_text(page, encoding="utf-8")
    elif html_out.exists():
        html_out.unlink()
    print("memorial:", ", ".join(p["name"] for p in data["people"]) if data["active"] else "off")


if __name__ == "__main__":
    main()
