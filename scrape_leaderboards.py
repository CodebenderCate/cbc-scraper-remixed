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

from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional, Sequence, Tuple

import requests
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn
from rich.table import Table

from common import (
    BASE_URL,
    DEFAULT_TIMEOUT,
    LEADERBOARD_URL,
    USER_AGENT,
    console,
    data_path,
    fetch_csrf_token,
    write_json,
)

BoardSpec = Tuple[int, int, str]

# Task names for each year
YEAR_TASKS = {
    2018: ["Task 0", "Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6", "Task 7"],
    2019: ["Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6a", "Task 6b", "Task 7"],
    2020: ["Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6", "Task 7", "Task 8", "Task 9"],
    2021: ["Task 0", "Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6", "Task 7", "Task 8", "Task 9", "Task 10"],
    2022: ["Task 0", "Task a1", "Task a2", "Task b1", "Task b2", "Task 5", "Task 6", "Task 7", "Task 8", "Task 9"],
    2023: ["Task 0", "Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6", "Task 7", "Task 8", "Task 9"],
    2024: ["Task 0", "Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6", "Task 7"],
    2025: ["Task 0", "Task 1", "Task 2", "Task 3", "Task 4", "Task 5", "Task 6", "Task 7"],
    2026: [f"Task {i}" for i in range(9)],
}
CURRENT_YEAR = max(YEAR_TASKS)
DEFAULT_FILE = f"leaderboard_stats_{CURRENT_YEAR}.json"

# Board format: Different API endpoint coordinates for different years
# The NSA Codebreaker API uses /data/board/{x}/{y} or /data/histboard/{year}/{x}/{y}
# where x and y are coordinates that changed between years:
#
# Pre-2022 format: Board 2/Y
#   - Participants: board 1/0
#   - Tasks: board 2/0, 2/1, 2/2, ... (2/Y where Y increments per task)
#
# Post-2022 format: Board 3+
#   - Participants: board 1/0
#   - Tasks: board 3/0, 4/0, 5/0, ... (X/0 where X increments per task)
def pre_2022_board_format(tasks: Sequence[str]) -> List[BoardSpec]:
    """Board coordinates for 2018-2021: tasks live at 2/0, 2/1, 2/2, ..."""
    return [(1, 0, "Participants")] + [(2, i, name) for i, name in enumerate(tasks)]


def post_2022_board_format(tasks: Sequence[str]) -> List[BoardSpec]:
    """Board coordinates for 2022 onward: tasks live at 3/0, 4/0, 5/0, ..."""
    return [(1, 0, "Participants")] + [(3 + i, 0, name) for i, name in enumerate(tasks)]


# Generate configs
YEAR_TASK_CONFIGS: Dict[int, List[BoardSpec]] = {
    year: pre_2022_board_format(tasks) if year <= 2021 else post_2022_board_format(tasks)
    for year, tasks in YEAR_TASKS.items()
}

def get_tokens() -> Tuple[Dict[str, str], str]:
    """Get the CSRF token and any cookies from the leaderboard page."""
    console.print("[dim]Fetching session and CSRF token...[/dim]")

    session = requests.Session()
    csrf_token = fetch_csrf_token(session)

    console.print("[green]CSRF token acquired[/green]")
    return session.cookies.get_dict(), csrf_token


def fetch_table_data(
    board_x: int,
    board_y: int,
    session_cookies: Dict[str, str],
    csrf_token: str,
    year: Optional[int] = None,
) -> Any:
    """Fetch data from the API endpoint"""
    if year is not None and year != CURRENT_YEAR:
        url = f"{BASE_URL}/data/histboard/{year}/{board_x}/{board_y}"
    else:
        url = f"{BASE_URL}/data/board/{board_x}/{board_y}"

    headers = {
        "User-Agent": USER_AGENT,
        "X-CSRFToken": csrf_token,
        "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Referer": LEADERBOARD_URL,
    }

    payload = {
        "draw": 1,
        "start": 0,
        "length": -1,  # -1 means get all records
    }

    response = requests.post(
        url, headers=headers, cookies=session_cookies, data=payload, timeout=DEFAULT_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def scrape_leaderboard(
    year: Optional[int] = None,
    session_cookies: Optional[Dict[str, str]] = None,
    csrf_token: Optional[str] = None,
    progress: Optional[Progress] = None,
    task_id: Optional[Any] = None,
) -> Tuple[Dict[str, list], Dict[str, str], str]:
    """Scrape the NSA Codebreaker leaderboard for a specific year"""
    # Get tokens if not provided
    if session_cookies is None or csrf_token is None:
        session_cookies, csrf_token = get_tokens()

    year_label = year if year is not None else CURRENT_YEAR

    # Dictionary to store all scraped data
    scraped_data: Dict[str, list] = {}
    failed_tables = []

    # Get task configuration for this year
    tables_to_scrape = YEAR_TASK_CONFIGS[year_label]

    # Fetch all tables in parallel using ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=10) as executor:
        # Submit all fetch tasks
        future_to_table = {
            executor.submit(
                fetch_table_data, board_x, board_y, session_cookies, csrf_token, year
            ): table_name
            for board_x, board_y, table_name in tables_to_scrape
        }

        # Collect results as they complete
        for future in as_completed(future_to_table):
            table_name = future_to_table[future]
            try:
                api_response = future.result()
                if isinstance(api_response, dict) and isinstance(api_response.get("data"), list):
                    scraped_data[table_name] = api_response["data"]
                else:
                    failed_tables.append(table_name)
            except Exception as e:
                console.print(f"[red]Error fetching {table_name}: {e}[/red]")
                failed_tables.append(table_name)

            if progress and task_id is not None:
                progress.update(
                    task_id, advance=1, description=f"[cyan]Year {year_label}: {table_name}"
                )

    if failed_tables:
        raise RuntimeError(
            f"Failed to fetch {len(failed_tables)} leaderboard table(s) for {year_label}"
        )

    return scraped_data, session_cookies, csrf_token


def parse_count(value: Any) -> int:
    """Parse an integer that may arrive as a string with thousands separators."""
    if isinstance(value, str):
        return int(value.replace(",", ""))
    return int(value)


def analyze_participants(participants_data: Sequence[Sequence[Any]]) -> Dict[str, Any]:
    """Analyze participants data to get total counts"""
    if not participants_data:
        return {"total_participants": 0, "by_school": []}

    total_participants = 0
    school_data = []

    for row in participants_data:
        if len(row) >= 2:
            try:
                participant_count = parse_count(row[1])
            except (ValueError, TypeError):
                continue
            total_participants += participant_count
            school_data.append({"school": row[0], "participants": participant_count})

    return {"total_participants": total_participants, "by_school": school_data}


def analyze_task_solves_from_individual_boards(
    scraped_data: Dict[str, Sequence[Sequence[Any]]], year: int = CURRENT_YEAR
) -> Dict[str, Dict[str, Any]]:
    """Analyze task solve data from individual task boards

    Column structure by year:
    2022-2026: [School, Solvers, Scorers, First Solution]
    2018-2021: [University, Players, Solvers, First Solution]
    """
    task_stats = {}

    school_col = 0
    solvers_col = 1 if year >= 2022 else 2
    scorers_col = 2 if year >= 2022 else 1

    for board_name, board_data in scraped_data.items():
        if board_name == "Participants" or not board_name.startswith("Task"):
            continue

        total_solvers = 0
        total_scorers = 0
        schools = []

        for row in board_data:
            if len(row) <= max(solvers_col, scorers_col):
                continue

            try:
                solvers = parse_count(row[solvers_col])
            except (ValueError, TypeError):
                solvers = 0

            try:
                scorers = parse_count(row[scorers_col])
            except (ValueError, TypeError):
                scorers = 0

            if solvers > 0 or scorers > 0:
                total_solvers += solvers
                total_scorers += scorers
                schools.append({
                    "school": row[school_col],
                    "solvers": solvers,
                    "scorers": scorers,
                })

        task_stats[board_name] = {
            "total_solvers": total_solvers,
            "total_scorers": total_scorers,
            "schools": schools,
        }

    return task_stats


def calculate_solve_rates(
    participants_total: int, task_stats: Dict[str, Dict[str, Any]]
) -> Dict[str, Dict[str, Any]]:
    """Calculate solve rates for each task"""
    solve_rates = {}

    for task_name, stats in task_stats.items():
        total_solvers = stats["total_solvers"]
        total_scorers = stats.get("total_scorers", 0)
        solve_rate = (total_solvers / participants_total * 100) if participants_total > 0 else 0
        scorer_rate = (total_scorers / participants_total * 100) if participants_total > 0 else 0

        solve_rates[task_name] = {
            "total_solvers": total_solvers,
            "total_scorers": total_scorers,
            "total_participants": participants_total,
            "solve_rate_percent": round(solve_rate, 2),
            "scorer_rate_percent": round(scorer_rate, 2),
        }

    return solve_rates


def save_results(data: Dict[str, Any], filename: str = "leaderboard_stats.json") -> None:
    """Save results to JSON file"""
    filepath = write_json(filename, data)
    console.print(f"[green]Results saved to {filepath}[/green]")


def load_archived_data() -> Dict[str, Any]:
    """Load archived leaderboard data"""
    filepath = data_path("archived_leaderboards.json")
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        console.print(f"[yellow]Warning: {filepath} is corrupted, starting fresh[/yellow]")
        return {}


def save_archived_data(archive: Dict[str, Any]) -> None:
    """Save archived leaderboard data"""
    filepath = write_json("archived_leaderboards.json", archive)
    console.print(f"[green]Archived data saved to {filepath}[/green]")


def display_summary(total_participants: int, total_schools: int, year: int = CURRENT_YEAR) -> None:
    """Display overall summary statistics"""
    summary_text = f"""
[bold cyan]NSA Codebreaker Challenge Statistics ({year})[/bold cyan]

[yellow]Total Participants:[/yellow] {total_participants:,}
[yellow]Total Schools:[/yellow] {total_schools:,}
    """
    console.print(Panel(summary_text, title="Challenge Overview", border_style="blue"))


def task_sort_key(task_name: str) -> Tuple[int, str, int]:
    """Create sort key for task names to handle variants like 6a, 6b, a1, b2, etc."""
    # Extract the part after "Task "
    task_part = task_name.replace("Task ", "")

    # Handle different formats:
    # "5" -> (5, '', 0)
    # "6a" -> (6, 'a', 0)
    # "a1" -> (0, 'a', 1) - special case for 2022, comes after Task 0
    # "b2" -> (0, 'b', 2) - special case for 2022

    if task_part.isdigit():
        # Simple number: "5"
        return (int(task_part), "", 0)
    if re.match(r"^\d+[a-z]$", task_part):
        # Number followed by letter: "6a"
        return (int(task_part[:-1]), task_part[-1], 0)
    if re.match(r"^[a-z]\d+$", task_part):
        # Letter followed by number: "a1", "b2" (2022 format); sorts between 0 and 5
        return (0, task_part[0], int(task_part[1:]))
    # Fallback
    return (999, task_part, 0)


def solve_rate_color(solve_rate: float) -> str:
    """Pick the display color for a solve rate percentage."""
    if solve_rate >= 25:
        return "green"
    if solve_rate >= 2:
        return "yellow"
    return "red"


def display_solve_rates(solve_rates: Dict[str, Dict[str, Any]]) -> None:
    """Display task solve rates in a formatted table"""
    total_participants = (
        next(iter(solve_rates.values()))["total_participants"] if solve_rates else 0
    )

    table = Table(
        title=f"Task Solve Rates\n(Total Participants: {total_participants:,})",
        show_header=True,
        header_style="bold magenta",
    )

    table.add_column("Task", style="cyan", no_wrap=True)
    table.add_column("Solvers", justify="right")
    table.add_column("Solve Rate", justify="right")
    table.add_column("Scorers", justify="right")
    table.add_column("Scorer Rate", justify="right")

    sorted_tasks = sorted(solve_rates.items(), key=lambda x: task_sort_key(x[0]))

    for task_name, stats in sorted_tasks:
        solve_rate = stats["solve_rate_percent"]
        solvers = stats["total_solvers"]
        scorers = stats.get("total_scorers", 0)
        scorer_rate = stats.get("scorer_rate_percent", 0)
        color = solve_rate_color(solve_rate)
        scorer_color = solve_rate_color(scorer_rate)

        task_display = task_name.replace("Task ", "")

        table.add_row(
            task_display,
            f"[{color}]{solvers:,}[/{color}]",
            f"[{color}]{solve_rate:.2f}%[/{color}]",
            f"[{scorer_color}]{scorers:,}[/{scorer_color}]",
            f"[{scorer_color}]{scorer_rate:.2f}%[/{scorer_color}]",
        )

    console.print(table)


def load_and_display(filename: str = DEFAULT_FILE, year: Optional[int] = None) -> None:
    """Load data from JSON file or archive and display it"""
    # If a specific year is requested, try to load from archive
    if year is not None and year != CURRENT_YEAR:
        archive = load_archived_data()
        year_key = str(year)

        if year_key in archive:
            results = archive[year_key]
        else:
            console.print(
                f"[red]Error: Year {year} not found in archive. "
                f"Run with --year {year} to scrape it first.[/red]"
            )
            sys.exit(1)
    else:
        # Load from specified file
        filepath = data_path(filename)
        try:
            with open(filepath, "r") as f:
                results = json.load(f)
        except FileNotFoundError:
            console.print(
                f"[red]Error: {filepath} not found. Run without --display to scrape data first.[/red]"
            )
            sys.exit(1)
        except json.JSONDecodeError:
            console.print(f"[red]Error: Invalid JSON in {filepath}[/red]")
            sys.exit(1)

    # Extract data from results
    participants_analysis = results.get("participants_analysis", {})
    total_participants = participants_analysis.get("total_participants", 0)
    total_schools = len(participants_analysis.get("by_school", []))
    solve_rates = results.get("solve_rates", {})

    # Display results with rich
    display_year = results.get("year", CURRENT_YEAR)
    console.print()
    display_summary(total_participants, total_schools, display_year)
    console.print()
    display_solve_rates(solve_rates)


def requested_years(year: Optional[int], all_years: bool) -> List[Optional[int]]:
    """Years selected on the command line; ``None`` stands for the live current year."""
    if all_years:
        return [*sorted(y for y in YEAR_TASKS if y != CURRENT_YEAR), None]
    if year:
        return [None if year == CURRENT_YEAR else year]
    return [None]  # Current year only


def display_years(years: Sequence[Optional[int]], filename: str) -> None:
    """Display each requested year, separated by a rule when there are several."""
    for index, year in enumerate(years):
        load_and_display(filename, year)
        if index < len(years) - 1:
            console.print("\n" + "=" * 80 + "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="NSA Codebreaker leaderboard scraper and stats viewer"
    )
    parser.add_argument(
        "--display",
        "-d",
        action="store_true",
        help="Display data from existing JSON file without scraping",
    )
    parser.add_argument(
        "--file",
        "-f",
        default=DEFAULT_FILE,
        help=f"Current year JSON file (default: {DEFAULT_FILE})",
    )
    parser.add_argument(
        "--year",
        "-y",
        type=int,
        choices=sorted(YEAR_TASKS),
        help="Challenge year; defaults to the current configured year",
    )
    parser.add_argument(
        "--all-years", "-a", action="store_true", help="Scrape all configured years"
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    years_to_scrape = requested_years(args.year, args.all_years)

    if args.display:
        # Just display existing data (every requested year)
        console.print("[bold cyan]Loading and displaying existing data...[/bold cyan]\n")
        display_years(years_to_scrape, args.file)
        return 0

    # Scrape and display
    console.print("[bold cyan]Starting NSA Codebreaker leaderboard scraper...[/bold cyan]\n")

    # Load archived data
    archive = load_archived_data()

    # Filter out years that already exist in archive (except current year)
    years_to_actually_scrape: List[Optional[int]] = []

    for year in years_to_scrape:
        year_label = year if year is not None else CURRENT_YEAR

        # Always scrape current year, skip archived years
        if year is None or str(year_label) not in archive:
            years_to_actually_scrape.append(year)
        else:
            console.print(
                f"[yellow]Year {year_label} already exists in archive, skipping scrape[/yellow]"
            )

    # Scrape years that need scraping
    if years_to_actually_scrape:
        try:
            session_cookies, csrf_token = get_tokens()
        except (requests.RequestException, ValueError) as exc:
            console.print(f"[red]Could not prepare leaderboard requests: {exc}[/red]")
            return 1

        # Calculate total tasks for progress bar
        total_tasks = sum(
            len(YEAR_TASK_CONFIGS[y if y is not None else CURRENT_YEAR])
            for y in years_to_actually_scrape
        )

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]Scraping leaderboards...", total=total_tasks)

            for year in years_to_actually_scrape:
                year_label = year if year is not None else CURRENT_YEAR

                # Scrape the data
                try:
                    scraped_data, session_cookies, csrf_token = scrape_leaderboard(
                        year, session_cookies, csrf_token, progress, task
                    )
                except RuntimeError as exc:
                    console.print(f"[red]{exc}[/red]")
                    return 1

                if not scraped_data:
                    console.print(f"[red]Failed to scrape data for {year_label}[/red]")
                    continue

                # Analyze participants
                participants_analysis = analyze_participants(scraped_data.get("Participants", []))
                total_participants = participants_analysis["total_participants"]

                # Analyze task solves from individual task boards
                task_stats = analyze_task_solves_from_individual_boards(scraped_data, year_label)

                # Compile final results
                results = {
                    "year": year_label,
                    "participants_analysis": participants_analysis,
                    "task_statistics": task_stats,
                    "solve_rates": calculate_solve_rates(total_participants, task_stats),
                    "raw_data": scraped_data,
                }

                # Save to archive or current year file
                if year is None:  # Current year
                    save_results(results, args.file)
                else:  # Historical year - add to archive
                    archive[str(year_label)] = results

    # Save archive if we added anything to it
    if any(y is not None for y in years_to_actually_scrape):
        save_archived_data(archive)

    # Display results for all requested years
    display_years(years_to_scrape, args.file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
