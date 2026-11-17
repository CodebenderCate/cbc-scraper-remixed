<div align="center">

# 🔐 NSA Codebreaker Challenge Stats

**Leaderboard solve rates and your own progress, straight from this repo.**

![License](https://img.shields.io/badge/license-GPL--3.0-blue)
![Python](https://img.shields.io/badge/python-3.8%2B-3776AB)

*A remix of [cbc-skibidi/cbc-scraper](https://github.com/cbc-skibidi/cbc-scraper) · [see what changed](#-whats-different-from-the-original)*

</div>

---

## ⚡ Run it

1. Open the page (**<https://codebendercate.github.io/cbc-scraper-remixed/>**) and drag its button to your bookmarks bar, once. On a phone or tablet there is no bookmarks bar: tap **Copy bookmark code** on that page and follow the steps under it. The phone bookmark is a short loader: it fetches the script from that page's site each time, because phones cut a bookmark holding the whole script short.
2. Log in at <https://nsa-codebreaker.org> and click the bookmark.

It reads your data and shows your stats on the site. No downloads, no uploads. The script is [`browser/cbc-stats.user.js`](browser/cbc-stats.user.js).

## 💻 Command-line tools

The original scripts, kept and fixed.

```bash
# Using uv (recommended)
uv venv && source .venv/bin/activate && uv pip install -e .

# Using pip
python -m venv .venv && source .venv/bin/activate && pip install -e .
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

### Leaderboards

```bash
cbc-leaderboards                      # current year (2026)
cbc-leaderboards --all-years          # 2018 – 2026
cbc-leaderboards --year 2023          # one specific year
cbc-leaderboards --display            # show cached data
cbc-leaderboards --display --all-years
```

Output: `data/leaderboard_stats_2026.json` and `data/archived_leaderboards.json`. No authentication is required. Color-coded solve rates: 🟢 ≥ 25% · 🟡 2–25% · 🔴 < 2%.

### Submissions

```bash
cbc-submissions                       # scrape your submissions
cbc-submissions --display             # show cached data
cbc-submissions --display --year 2025
```

Credentials come from the environment, or you are prompted:

```bash
export CBC_EMAIL="your.email@example.com"
export CBC_PASSWORD="your_password"
```

Output: `data/submission_stats_2026.json`, with task statistics and submission times but no submitted answers or response text. `python scrape_leaderboards.py` and `python scrape_submissions.py` still work.

The `data/` directory and local environment files are excluded from Git. Before sharing a fork or archive, check it for personal submissions, credentials, and challenge solutions.

## ⏱️ How time is calculated

**Pass/fail detection**

| Year | Method |
|---|---|
| 2026, Tasks 0–8 | Response hash compared with the confirmed success hash |
| 2025, Tasks 0–6 | Original success hashes |
| 2025, Task 7 | Original fallback check |

**Time tracking**

| Task | Time spent |
|---|---|
| First task | `task_completion − first_submission` |
| Passed task | `task_completion − previous_task_completion` |
| Latest unfinished task | `now − previous_task_completion` (even with 0 submissions) |

Timestamps without an offset from the Codebreaker API are interpreted as UTC. `--display` shows the saved snapshot; run the scraper again to refresh time on an unfinished task.

## 🧪 Development

```bash
pip install -e '.[dev]'
ruff check .
pytest
```

After changing `browser/cbc-stats.user.js`, rebuild the page's bookmarks and its hosted copy of the script (`docs/cbc-stats.js`, which the phone bookmark loads):

```bash
npm install --no-save terser@5 && node browser/build-bookmark.js
node --test tests/js/cbc-stats.test.js
```

## 🔀 What's different from the original

This project is a remix of **[cbc-skibidi/cbc-scraper](https://github.com/cbc-skibidi/cbc-scraper)**. Both scripts started byte-for-byte identical to the original's `effc8dd` ("Initial clean CBC scraper package").

| File | Change | Lines |
|---|---|---|
| [`docs/index.html`](docs/index.html) | 🆕 Page with the one-click bookmark that scrapes in the browser | |
| [`common.py`](common.py) | 🆕 Shared CSRF, User-Agent, timeout and JSON helpers | +75 |
| [`tests/`](tests) | 🆕 Python tests | +141 |
| [`scrape_leaderboards.py`](scrape_leaderboards.py) | ✏️ Refactored, typed, fixed | +302 / −262 |
| [`scrape_submissions.py`](scrape_submissions.py) | ✏️ Refactored, typed, fixed | +143 / −114 |
| [`pyproject.toml`](pyproject.toml) | ✏️ Build system, console commands, dev tools | +26 / −1 |
| `README.md` | ✏️ Rewritten | — |
| `.gitignore` | ♻️ Kept from the original, plus tool caches | +4 |
| `.gitattributes` | Present in the remix only; unchanged | — |

<details>
<summary><b>🐛 Bug fixes</b></summary>

- **Timeouts:** every request in `scrape_submissions.py` now has one; before, login and paging could hang forever.
- **Exit codes:** failures in `scrape_submissions.py` used to exit `0`. They now return `1`, and `main()` is wrapped in `sys.exit(...)`.
- **Import side effects:** `data/` is no longer created when a module is imported (even `--help` used to write to disk). It is created when something is saved.
- **Login check:** a rejected login is detected by the redirect target instead of a page-text heuristic.
- **`--display --all-years`:** previously ignored; now displays every selected year.
- **Misleading errors:** a bad response while scraping no longer reports "Login failed".

</details>

<details>
<summary><b>🧹 Structure and packaging</b></summary>

- The CSRF regex, User-Agent and token fetch lived in both scripts; they are now in `common.py`.
- `int(x.replace('task', ''))` was repeated four times; it is now `task_number()`.
- Removed a dead `school_col = 0` branch; replaced two assigned lambdas with `def`s; `save_results` now uses the Rich console like everything else.
- Added type hints, `main(argv)` for testability, `[build-system]`, the `cbc-leaderboards` and `cbc-submissions` commands, and a `dev` extra with ruff and pytest.

</details>

To reproduce the comparison yourself:

```bash
git clone https://github.com/cbc-skibidi/cbc-scraper /tmp/original
git diff --no-index /tmp/original/scrape_submissions.py scrape_submissions.py
```

## 📜 License & credits

Released under the **GNU GPL v3 or later**. See [`COPYING`](COPYING).

The source files keep the original copyright header (`Copyright (C) 2025 code-zm`). Original project: <https://github.com/cbc-skibidi/cbc-scraper>.

This is an unofficial tool and is not affiliated with or endorsed by the NSA or the Codebreaker Challenge.
