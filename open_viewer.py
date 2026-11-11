# Copyright (C) 2025 code-zm
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Open the offline stats viewer (browser/viewer.html) in the default web browser.

Standard library only: no install and no dependencies are needed.
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path
from typing import Optional, Sequence

VIEWER = Path(__file__).resolve().parent / "browser" / "viewer.html"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Open the offline Codebreaker stats viewer in your browser")
    parser.add_argument("--no-open", action="store_true", help="Only print the viewer's file:// URL")
    args = parser.parse_args(argv)

    if not VIEWER.is_file():
        print(f"Viewer not found at {VIEWER}", file=sys.stderr)
        return 1

    url = VIEWER.as_uri()
    print(url)
    if args.no_open:
        return 0
    if not webbrowser.open(url):
        print("Could not launch a browser automatically; paste the URL above into one.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
