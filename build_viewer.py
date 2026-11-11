"""Rebuild browser/viewer.html so it is a single self-contained file, and publish a copy
as docs/index.html (served by GitHub Pages, so the viewer opens straight from the repo).

The viewer reuses the logic in browser/cbc-stats.user.js. To keep the viewer usable
by double-clicking one downloaded file, that logic is embedded between the markers
below. Run this after editing the userscript; a test fails if they drift apart.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
BROWSER = ROOT / "browser"
PAGES = ROOT / "docs" / "index.html"
START = "<!-- BEGIN EMBEDDED cbc-stats.user.js -->"
END = "<!-- END EMBEDDED cbc-stats.user.js -->"


def embedded_block(core: str) -> str:
    return f"{START}\n<script>\n{core.rstrip()}\n</script>\n{END}"


def build() -> bool:
    core = (BROWSER / "cbc-stats.user.js").read_text()
    viewer = BROWSER / "viewer.html"
    html = viewer.read_text()
    head, rest = html.split(START, 1) if START in html else (None, None)
    if head is None:
        old = '<script src="cbc-stats.user.js"></script>'
        assert old in html, "viewer.html has neither the markers nor the <script src>"
        new = html.replace(old, embedded_block(core))
    else:
        tail = rest.split(END, 1)[1]
        new = head + embedded_block(core) + tail
    changed = new != html or not PAGES.exists() or PAGES.read_text() != new
    viewer.write_text(new)
    PAGES.write_text(new)
    return changed


if __name__ == "__main__":
    print("viewer.html updated" if build() else "viewer.html already up to date")
