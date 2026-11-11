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

"""Helpers shared by the leaderboard and submissions scrapers."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests
from rich.console import Console

console = Console()

BASE_URL = "https://nsa-codebreaker.org"
LEADERBOARD_URL = f"{BASE_URL}/leaderboard"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
DEFAULT_TIMEOUT = 30

# The CSRF token is embedded in the page's inline JavaScript.
CSRF_PATTERN = re.compile(
    r'xhr\.setRequestHeader\(["\']X-CSRFToken["\']\s*,\s*["\']([^"\']+)["\']\)'
)

# Relative on purpose: it is only created when something is saved.
DATA_DIR = Path("data")


def data_path(filename: str) -> Path:
    """Return the path of a file inside the data directory (without creating it)."""
    return DATA_DIR / filename


def write_json(filename: str, data: Any) -> Path:
    """Write ``data`` as JSON into the data directory, creating it on demand."""
    filepath = data_path(filename)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)
    return filepath


def extract_csrf_token(response: requests.Response) -> str:
    """Pull the CSRF token out of a page, raising ValueError if it is missing."""
    match = CSRF_PATTERN.search(response.text)
    if not match:
        raise ValueError(
            f"No CSRF token found at {response.url} "
            f"(content type: {response.headers.get('Content-Type', 'unknown')})."
        )
    return match.group(1)


def fetch_csrf_token(session: requests.Session, timeout: int = 20) -> str:
    """Load the leaderboard page with ``session`` and return its CSRF token."""
    response = session.get(
        LEADERBOARD_URL, headers={"User-Agent": USER_AGENT}, timeout=timeout
    )
    response.raise_for_status()
    return extract_csrf_token(response)
