<div align="center">

# 🔐 NSA Codebreaker Challenge Stats

**Leaderboard solve rates and your own progress, straight from this repo.**

![License](https://img.shields.io/badge/license-GPL--3.0-blue)
![Python](https://img.shields.io/badge/python-3.8%2B-3776AB)

*A remix of [cbc-skibidi/cbc-scraper](https://github.com/cbc-skibidi/cbc-scraper) · [see what changed](#-whats-different-from-the-original)*

</div>

---

## ⚡ Automatic: scrape from inside the browser

[`browser/cbc-stats.user.js`](browser/cbc-stats.user.js) runs on nsa-codebreaker.org while you are logged in. It fetches all your submission pages and the leaderboards itself, using your existing session, and adds a **Stats** tab to the site. Nothing to download or upload, and no email or password is read.

**Quick way, no extension (repeat each visit):**
1. Log in at <https://nsa-codebreaker.org>.
2. Open the browser console (**F12 → Console**), paste the entire contents of `browser/cbc-stats.user.js`, press Enter. (Chrome/Edge may ask you to type `allow pasting` first.)
3. Click **Stats** in the top nav, then **Load**.

**Permanent way:** install [Tampermonkey](https://www.tampermonkey.net/), create a new script, paste in the file, and save. The **Stats** tab then appears on every visit.

This works from a private repo and needs no GitHub Pages. It can't live on a Pages site, because browsers stop one website from reading your logged-in session on another.

## 🌐 Offline viewer (manual, from saved files)

No terminal, no install, no login. Open the viewer:

**<https://codebendercate.github.io/cbc-scraper-remixed/>**

It is a single page ([`docs/index.html`](docs/index.html)) that you give JSON files. It shows the stats and nothing else. You can also download that one file and double-click it.

> **Repo owner, one-time setup:** the link above goes live after you enable GitHub Pages. In the repository open **Settings → Pages → Build and deployment**, choose **Deploy from a branch**, pick your default branch and the **`/docs`** folder, then save.

### Give it data

Drop files onto the page, or click to choose them. You can pick several at once.

| File | How to get it |
|---|---|
| **Your submissions** | While logged in, open <https://nsa-codebreaker.org/my-submissions/>, then `/my-submissions/2`, `/3`… and save each page with **Ctrl+S**. Select all of them together. |
| **Leaderboards** | `data/leaderboard_stats_*.json` or `data/archived_leaderboards.json` from the command-line tool below. |
| **Python tool stats** | `data/submission_stats_*.json` |
| **Stats JSON** | The file the page's **Download stats JSON** button saves. |

Raw saved submission pages contain your submitted answers and the site's responses, so delete them once you've loaded them. The viewer never displays or re-exports that text.

### 🛡️ Privacy

- **Nothing leaves your browser.** The page carries a content-security-policy that makes the browser refuse every network request, and it contains no code that makes any. Your files are read locally.
- **No answers or responses are displayed, kept or exported.** Each response is hashed with SHA-256 the moment the file is read, and the text and submitted answer are discarded.
- **Aggregate output only:** attempts, pass/fail and time per task, labelled "Task N". The embedded success values are one-way hashes of the site's success message and cannot be turned back into an answer or a hint.

> **Status:** tested in a real browser, both from `file://` and over `http://`, with sample files: correct stats, no answer text in the page or in its download, and no network requests. It has not been run on a real account's saved pages, because no credentials were available.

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

## 🔀 What's different from the original

This project is a remix of **[cbc-skibidi/cbc-scraper](https://github.com/cbc-skibidi/cbc-scraper)**. Both scripts started byte-for-byte identical to the original's `effc8dd` ("Initial clean CBC scraper package").

| File | Change | Lines |
|---|---|---|
| [`docs/index.html`](docs/index.html) | 🆕 The viewer: one self-contained page, reads saved JSON, no network | +359 |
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
