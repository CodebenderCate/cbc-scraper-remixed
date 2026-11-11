<div align="center">

# 🔐 NSA Codebreaker Challenge Stats

**Leaderboard solve rates and your own progress — right inside nsa-codebreaker.org.**

![License](https://img.shields.io/badge/license-GPL--3.0-blue)
![Python](https://img.shields.io/badge/python-3.8%2B-3776AB)
![Offline](https://img.shields.io/badge/viewer-offline%20%C2%B7%20no%20network-00528d)
![Privacy](https://img.shields.io/badge/answers%20%26%20responses-never%20shown%20or%20saved-2ea44f)

*A remix of [cbc-skibidi/cbc-scraper](https://github.com/cbc-skibidi/cbc-scraper) · [see what changed](#-whats-different-from-the-original)*

</div>

---

## 📑 Contents

- [Overview](#-overview)
- [Offline viewer (recommended)](#-offline-viewer-recommended)
- [Browser userscript](#-browser-userscript)
- [Command-line tools](#-command-line-tools)
- [Privacy](#-privacy)
- [How time is calculated](#-how-time-is-calculated)
- [Development](#-development)
- [What's different from the original](#-whats-different-from-the-original)
- [License & credits](#-license--credits)

## ✨ Overview

| | Offline viewer | Browser userscript | Command-line tools |
|---|---|---|---|
| **Where it runs** | A local HTML file opened from your drive | On nsa-codebreaker.org | Your terminal |
| **Network** | **None** (blocked by the page's CSP) | Same-origin requests only | Scrapes the site |
| **Login** | None: you hand it saved JSON | Uses the account already logged in | Email and password |
| **Setup** | None | A userscript manager | `pip install` |
| **Look** | Site-style panels | Native site style | Rich tables |

## 🖥️ Offline viewer (recommended)

One HTML file that you open from your hard drive. You give it JSON; it shows the stats. It makes no network requests at all: the page carries a content-security-policy that makes the browser refuse them.

### Open it — no terminal needed

| Way | Steps |
|---|---|
| 🌐 **Straight from the repo** | Open **<https://codebendercate.github.io/cbc-scraper-remixed/>** (GitHub Pages serves [`docs/index.html`](docs/index.html)). |
| 💾 **One downloaded file** | Download [`browser/viewer.html`](browser/viewer.html) (on GitHub: **Raw → Save As**) and double-click it. It is a single self-contained file. |
| ⌨️ **Launcher (optional)** | `python open_viewer.py` opens it in your default browser; the same as `cbc-viewer` after `pip install -e .`. |

Either way, your files are read **inside your browser tab**. The hosted page only delivers the HTML: it carries a content-security-policy that blocks every network request, so nothing you drop onto it can be sent anywhere.

> **Repo owner, one-time setup:** the hosted link goes live after you enable Pages. In the repository, go to **Settings → Pages → Build and deployment**, choose **Deploy from a branch**, pick your default branch and the **`/docs`** folder, then save.

### Give it data

Drop files onto the page, or click to choose them. You can select several at once and mix types.

| File | How to get it |
|---|---|
| **Your submissions** (raw pages) | While logged in, open <https://nsa-codebreaker.org/my-submissions/>, then `/my-submissions/2`, `/3`… and save each page with **Ctrl+S**. Select all of the saved files together. |
| **Python tool output** | `data/submission_stats_*.json`, `data/leaderboard_stats_*.json`, `data/archived_leaderboards.json` |
| **Userscript export** | The file from the userscript's **Download JSON** button |

The viewer detects each file's type, shows the matching panels, and can **Download stats JSON** (aggregates only). Raw saved pages contain your submitted answers and the site's responses, so delete them once you've loaded them. The viewer never displays or re-exports that text.

## 🌐 Browser userscript

Prefer to see the stats on the site itself? The script below needs a userscript manager but no files.

The script adds a **Stats** tab to the site's own navigation bar. It reuses the site's Bootstrap markup, so it looks like the rest of the Challenge website.

### Install

1. Install a userscript manager such as [Tampermonkey](https://www.tampermonkey.net/) or [Violentmonkey](https://violentmonkey.github.io/).
2. Create a new script and paste in the contents of [`browser/cbc-stats.user.js`](browser/cbc-stats.user.js).
3. Open <https://nsa-codebreaker.org> and look for **Stats** in the navbar.

> **No userscript manager?** Log in, open the browser console on any nsa-codebreaker.org page, and paste the file. The site's content-security-policy may block this; a userscript manager is more reliable.

### Use

| Tab | What you get |
|---|---|
| **My Submissions** | Attempts, pass status and time spent per task for the logged-in account, plus a totals row. **Download JSON** saves the aggregate stats. |
| **Leaderboard Stats** | Pick a year to see solvers and solve rate per task. 🟢 ≥ 25% · 🟡 2–25% · 🔴 < 2% |

If you are not logged in, **My Submissions** tells you to log in; it never prompts for credentials.

> **Status:** the offline viewer was exercised from `file://` in a real browser with sample files: correct stats, no answer text in the page or in its download, and no network requests. The leaderboard tab and the logged-out path were tested end-to-end in a real browser against the live site. **My Submissions** for a logged-in account has not been run against a live account, because no credentials were available. It follows the same endpoints as the Python tool and is covered by unit tests with mocked responses.

## 💻 Command-line tools

The original scripts are kept and improved.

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

Output: `data/leaderboard_stats_2026.json` and `data/archived_leaderboards.json`. No authentication is required.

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

## 🛡️ Privacy

The tools are built so they **cannot** reveal challenge content:

- **No answers or responses are displayed, kept or exported.** The viewer and the userscript hash each response with SHA-256 the moment a page is fetched and discards the text and the submitted answer. Only `{task, time, digest}` survives.
- **Aggregate output only.** Attempts, pass/fail and time per task. The browser export has no per-submission timeline.
- **No hints or task content.** Tasks appear only as "Task N". The embedded success values are one-way hashes of the site's success message and cannot be turned back into an answer or a hint.
- **Nothing leaves your machine.** The offline viewer cannot make network requests at all. The userscript makes same-origin requests to nsa-codebreaker.org only, with no third-party calls, analytics or storage.
- **No credentials.** The userscript never reads, asks for or stores an email or password.

These properties are covered by tests in [`tests/js/`](tests/js/cbc-stats.test.js).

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
ruff check .          # lint
pytest                # Python tests
node --test tests/js/cbc-stats.test.js   # userscript / viewer logic tests
python build_viewer.py                   # re-embed the userscript logic into the viewer after editing it
```

## 🔀 What's different from the original

This project is a remix of **[cbc-skibidi/cbc-scraper](https://github.com/cbc-skibidi/cbc-scraper)**. Both scripts started byte-for-byte identical to the original.

> **Full diff:** [`docs/diff-from-original.patch`](docs/diff-from-original.patch) is the complete unified diff against the original's `effc8dd` ("Initial clean CBC scraper package").

### Files

| File | Change | Lines |
|---|---|---|
| [`browser/viewer.html`](browser/viewer.html) | 🆕 Offline viewer: one self-contained file, reads saved JSON, no network | +683 |
| [`docs/index.html`](docs/index.html) | 🆕 Copy of the viewer served by GitHub Pages | +683 |
| [`build_viewer.py`](build_viewer.py) | 🆕 Embeds the shared logic into the viewer and refreshes the Pages copy | +41 |
| [`open_viewer.py`](open_viewer.py) | 🆕 Optional launcher that opens the viewer in your browser | +52 |
| [`browser/cbc-stats.user.js`](browser/cbc-stats.user.js) | 🆕 Userscript using the logged-in session and the site's style | +481 |
| [`common.py`](common.py) | 🆕 Shared CSRF, User-Agent, timeout and JSON helpers | +75 |
| [`tests/`](tests) | 🆕 Python and JavaScript tests | +284 |
| [`scrape_leaderboards.py`](scrape_leaderboards.py) | ✏️ Refactored, typed, fixed | +302 / −262 |
| [`scrape_submissions.py`](scrape_submissions.py) | ✏️ Refactored, typed, fixed | +143 / −114 |
| [`pyproject.toml`](pyproject.toml) | ✏️ Build system, console commands, dev tools | +27 / −1 |
| `README.md` | ✏️ Rewritten | — |
| `.gitignore` | ♻️ Kept from the original, plus tool caches | +5 |
| `.gitattributes` | Present in the remix only; unchanged | — |

### Behavior changes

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
<summary><b>🧹 Structure</b></summary>

- The CSRF regex, User-Agent and token fetch lived in both scripts; they are now in `common.py`.
- `int(x.replace('task', ''))` was repeated four times; it is now `task_number()`.
- Removed a dead `school_col = 0` branch; replaced two assigned lambdas with `def`s.
- `save_results` used `print` while everything else used the Rich console; it now matches.
- Added type hints, `main(argv)` for testability, and a ruff configuration.

</details>

<details>
<summary><b>📦 Packaging</b></summary>

- Added `[build-system]` and three console commands: `cbc-leaderboards`, `cbc-submissions` and `cbc-viewer`.
- Added a `dev` extra (`pytest`, `ruff`).

</details>

<details>
<summary><b>🌐 Browser versions (new)</b></summary>

- **Offline viewer** (`browser/viewer.html`, published as `docs/index.html` for GitHub Pages): a single file that reads saved JSON, with no network, no login and no terminal.
- Runs on nsa-codebreaker.org with the existing session, so **no login input**.
- Requests `/my-submissions/` with the trailing slash. The bare path 308-redirects to an `http://` URL, which browsers block as mixed content.
- Looks like the site: a navbar tab plus Bootstrap panels, tables and alerts.

</details>

### Reproduce the diff

```bash
git clone https://github.com/cbc-skibidi/cbc-scraper /tmp/original
git diff --no-index /tmp/original/scrape_submissions.py scrape_submissions.py
```

## 📜 License & credits

Released under the **GNU GPL v3 or later**. See [`COPYING`](COPYING).

The source files keep the original copyright header (`Copyright (C) 2025 code-zm`). Original project: <https://github.com/cbc-skibidi/cbc-scraper>.

This is an unofficial tool and is not affiliated with or endorsed by the NSA or the Codebreaker Challenge.
