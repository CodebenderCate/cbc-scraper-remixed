# NSA Codebreaker Challenge Scraper

Scripts to scrape and analyze NSA Codebreaker Challenge leaderboards and personal submissions.

## Installation

```bash
# Using uv (recommended)
uv venv && source .venv/bin/activate && uv pip install -e .

# Using pip
python -m venv .venv && source .venv/bin/activate && pip install -e .
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

## Usage

### Leaderboard Scraper

```bash
python scrape_leaderboards.py                    # Scrape 2026
python scrape_leaderboards.py --all-years        # Scrape 2018-2026
python scrape_leaderboards.py --year 2026        # Same live 2026 leaderboard
python scrape_leaderboards.py --year 2023        # Scrape specific year
python scrape_leaderboards.py --display          # Display cached data
```

**Output:**
- `data/leaderboard_stats_2026.json` - Current year
- `data/archived_leaderboards.json` - Historical years (2018-2025)

**Features:**
- Color-coded solve rates (🟢 ≥25% | 🟡 2-25% | 🔴 <2%)
- Fast parallel scraping (~2-3s current year, ~15-20s all years)
- No authentication required

### Submissions Scraper

```bash
python scrape_submissions.py            # Scrape your submissions
python scrape_submissions.py --display  # Display cached data
python scrape_submissions.py --display --year 2025  # Display a 2025 cache, if present
```

**Authentication** (prompts for input if not set):
```bash
export CBC_EMAIL="your.email@example.com"
export CBC_PASSWORD="your_password"
```

**Output:**
- `data/submission_stats_2026.json` - Task statistics and submission times, without submitted answers or response text

The `data/` directory and local environment files are excluded from Git. Before sharing a fork or archive, check it for personal submissions, credentials, and challenge solutions.

**Features:**
- Detects 2026 success responses for Tasks 0-8 using SHA-256 hashes of exact response text
- Keeps response text and submitted answers in memory only while analyzing; neither is saved to the JSON cache
- Calculates time spent on each task
- Shows attempts per task
- Tracks progress on current task

`--display` shows the saved snapshot. Run the scraper again to refresh time spent on an unfinished task.

**Time Calculation:**
- **Pass/Fail Detection:**
  - 2026 Tasks 0-8: Compares response message hashes against confirmed success hashes
  - 2025 Tasks 0-6: Uses the original success hashes; Task 7 retains the original fallback check
- **Time Tracking:**
  - Latest uncompleted task: `now - previous_task_completion` (tracks ongoing work, even with 0 submissions)
  - Passed tasks: `task_completion - previous_task_completion`
  - First task: `task_completion - first_submission`
  - Timestamps without an offset from the Codebreaker API are interpreted as UTC
