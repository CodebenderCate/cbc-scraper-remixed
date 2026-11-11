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
import getpass
import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import urlparse

import requests
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn
from rich.table import Table

from common import (
    BASE_URL,
    DEFAULT_TIMEOUT,
    USER_AGENT,
    console,
    data_path,
    fetch_csrf_token,
    write_json,
)

SUBMISSIONS_URL = f"{BASE_URL}/my-submissions"
LOGIN_URL = f"{BASE_URL}/login"

# SHA-256 of the exact response text returned for a successful submission.
# Keep each year's messages separate: the challenge changes them annually.
SUCCESS_HASHES_BY_YEAR = {
    2025: {
        'task0': '4210a265099e340d98e4b3d04e883245cde32999133c83f3af2931dcc5c440c3',
        'task1': '7e08cced5248f6d7f49d15ab6d410c1acf0aac1a04d5c1345e558b0ed0e86c42',
        'task2': '6f6ea131f6c4a001614adb60fe208e54b1da6dcd4aeef850cf4645dcc3ad0832',
        'task3': '537f4e3753b644d6d682dd43176841d957f970452a65897f72e486a17df3971d',
        'task4': 'c3a7e5b47da78cf8b07b6364f1a79fab02c1d5a6d35f36e04659a2157681af33',
        'task5': '6fa5737d513388d1e067927248ee33f0bef6f5909e3c56d72a0f1054e0a88f24',
        'task6': 'cac8981e08fe56e8b30807e24d5d08d0fab3beea9ef8538e42f036ced3e5052e',
    },
    2026: {
        'task0': 'c187208a3f802091a9644693232bb1d0fc17d4bc56f3f2bf0889540e9aec016d',
        'task1': '783b0a6da87dfa968a9b16b67dc065e39b96bda10da87464933cb91126281661',
        'task2': '994b2794914063eb6275f3302c6037079517a5ba7759d47106d32a34f9cc6653',
        'task3': 'd021f80719def7f29e468373039e9d89cc83929dcf30865855a5fcfbb24acc9e',
        'task4': 'e64a1ac613e4b0b6ef895828558b1fcef2df7f63608d0f7ecb30b2e9241e8888',
        'task5': 'e7adfd46116738ca7b09982ab254ef66559743c7ec3c6bc068cb031797e61f75',
        'task6': '67a275eab3056f672c059ca894093d8159e1e6ab3a9d550f0383c495d833b9da',
        'task7': '2acee304937ac154c7d5388460a80d072643c7f4ee63125d09150f966015bf64',
        'task8': 'fc06b0b5eee74903ef6368cede025960ec01f66a636120f101d74fc506742b0e',
    },
}
CURRENT_YEAR = max(SUCCESS_HASHES_BY_YEAR)
LAST_TASK_BY_YEAR = {2025: 7, 2026: 8}


def task_number(task_name: str) -> int:
    """Return the numeric part of a task key such as ``'task7'``."""
    return int(task_name.replace('task', ''))


def parse_timestamp(value: str) -> datetime:
    """Submission timestamps without an offset are UTC on the Codebreaker API."""
    timestamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)


def completion_timestamp(
    task_name: str, submissions: Sequence[Dict[str, Any]], year: int = CURRENT_YEAR
) -> Optional[datetime]:
    """Return the first successful submission time, or None."""
    if year == 2025 and task_name == 'task7':
        # The 2025 final-task response hash was not recorded by the original scraper.
        if not submissions:
            return None
        latest_sub = max(submissions, key=lambda s: parse_timestamp(s['at']))
        if latest_sub.get('response') and "It didn't work." not in latest_sub['response']:
            return parse_timestamp(latest_sub['at'])
        return None

    success_hash = SUCCESS_HASHES_BY_YEAR[year].get(task_name)
    if not success_hash:
        return None
    matches = [
        parse_timestamp(sub['at']) for sub in submissions
        if sub.get('response') and hashlib.sha256(sub['response'].encode()).hexdigest() == success_hash
    ]
    return min(matches) if matches else None


def check_task_passed(
    task_name: str, submissions: Sequence[Dict[str, Any]], year: int = CURRENT_YEAR
) -> bool:
    """Return whether any submission has this year's successful response."""
    return completion_timestamp(task_name, submissions, year) is not None


def login() -> requests.Session:
    """Log in to NSA Codebreaker using environment variables or prompts"""
    console.print("[dim]Logging in to NSA Codebreaker...[/dim]")

    # Get credentials from environment variables or prompt
    email = os.environ.get('CBC_EMAIL') or input("Email: ")
    password = os.environ.get('CBC_PASSWORD') or getpass.getpass("Password: ")

    session = requests.Session()
    headers = {'User-Agent': USER_AGENT}

    # The CSRF token comes from the leaderboard page (same as the leaderboard scraper)
    csrf_token = fetch_csrf_token(session, timeout=DEFAULT_TIMEOUT)

    # POST login credentials
    login_data = {
        'email': email,
        'password': password,
        'csrf_token': csrf_token,
        'next': '',
        'submit': 'Login'
    }

    response = session.post(
        LOGIN_URL, data=login_data, headers=headers, allow_redirects=True, timeout=DEFAULT_TIMEOUT
    )
    response.raise_for_status()

    # A rejected login re-renders the login page; a successful one redirects away from it.
    if urlparse(response.url).path.rstrip('/') == urlparse(LOGIN_URL).path:
        raise ValueError("Login failed - check credentials")

    console.print("[green]Logged in successfully[/green]")
    return session


def get_json_page(session: requests.Session, url: str) -> Dict[str, Any]:
    """GET one submissions page and decode it as JSON."""
    response = session.get(url, timeout=DEFAULT_TIMEOUT)
    response.raise_for_status()
    return response.json()


def scrape_all_submissions(
    session: requests.Session, base_url: str = SUBMISSIONS_URL
) -> List[Dict[str, Any]]:
    """Scrape all submission pages with progress bar"""
    all_submissions: List[Dict[str, Any]] = []

    # Start with the base page
    data = get_json_page(session, base_url)

    if not data:
        console.print("[red]Failed to get initial submissions data[/red]")
        return []

    all_submissions.extend(data.get('submissions', []))
    total_count = data.get('total_count', 0)
    per_page = data.get('per_page', 10)
    total_pages = math.ceil(total_count / per_page)

    console.print(f"[cyan]Total submissions: {total_count}[/cyan]")
    console.print(f"[cyan]Total pages: {total_pages}[/cyan]")

    # Create progress bar
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Scraping submissions...", total=total_pages)
        progress.update(task, advance=1)  # First page already done

        # Continue with numbered pages while there's a next page
        page = 2
        while data.get('next') and page <= total_pages:
            data = get_json_page(session, f"{base_url}/{page}")

            if not data:
                console.print(f"[red]Failed to get page {page}, stopping[/red]")
                break

            all_submissions.extend(data.get('submissions', []))
            progress.update(task, advance=1)
            page += 1

    return all_submissions


def analyze_submissions(
    submissions: Sequence[Dict[str, Any]], year: int = CURRENT_YEAR
) -> Dict[str, Dict[str, Any]]:
    """Analyze submissions to get stats per task"""
    if not submissions:
        return {}
    task_data: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        'submissions': [],
        'count': 0,
        'first_at': None,
        'last_at': None,
        'time_spent_hours': 0
    })

    # Group submissions by task
    for sub in submissions:
        task = sub['task']
        timestamp = parse_timestamp(sub['at'])

        task_data[task]['submissions'].append(sub)
        task_data[task]['count'] += 1

        if task_data[task]['first_at'] is None or timestamp < task_data[task]['first_at']:
            task_data[task]['first_at'] = timestamp

        if task_data[task]['last_at'] is None or timestamp > task_data[task]['last_at']:
            task_data[task]['last_at'] = timestamp

    # Calculate time spent
    # Sort tasks by number to process in order
    sorted_task_names = sorted(task_data.keys(), key=task_number)
    now = datetime.now(timezone.utc)
    latest_task = sorted_task_names[-1] if sorted_task_names else None

    # Check which tasks were passed using response message hashes
    task_passed = {}
    for task in sorted_task_names:
        task_data[task]['completed_at'] = completion_timestamp(
            task, task_data[task]['submissions'], year
        )
        task_passed[task] = task_data[task]['completed_at'] is not None
        task_data[task]['passed'] = task_passed[task]

    # If the latest task with submissions was passed, add the next task (even if no submissions yet)
    if latest_task and task_passed.get(latest_task, False):
        latest_task_num = task_number(latest_task)
        if latest_task_num < LAST_TASK_BY_YEAR[year]:
            next_task = f'task{latest_task_num + 1}'
            if next_task not in task_data:
                # Add placeholder for the next task they're working on
                task_data[next_task] = {
                    'submissions': [],
                    'count': 0,
                    'first_at': task_data[latest_task]['completed_at'],
                    'last_at': task_data[latest_task]['completed_at'],
                    'completed_at': None,
                    'time_spent_hours': 0,
                    'passed': False
                }
                sorted_task_names.append(next_task)
                sorted_task_names.sort(key=task_number)
                task_passed[next_task] = False
                latest_task = next_task

    for i, task in enumerate(sorted_task_names):
        data = task_data[task]
        previous_completion = None
        if i > 0:
            previous_completion = task_data[sorted_task_names[i - 1]]['completed_at']
        start = previous_completion or data['first_at']
        end = data['completed_at'] or (now if task == latest_task else data['last_at'])
        if start and end:
            data['time_spent_hours'] = round(max(0, (end - start).total_seconds()) / 3600, 2)

    return dict(task_data)


def display_results(task_data: Dict[str, Dict[str, Any]]) -> None:
    """Display results using rich"""
    # Sort tasks by task number
    sorted_tasks = sorted(task_data.keys(), key=task_number)

    # Create table
    table = Table(title="NSA Codebreaker Submission Statistics", show_header=True, header_style="bold magenta")
    table.add_column("Task", style="cyan", width=10)
    table.add_column("Attempts", justify="right", style="yellow")
    table.add_column("Passed", justify="center")
    table.add_column("Time Spent", justify="right", style="green")

    total_attempts = 0
    total_hours = 0.0

    for task in sorted_tasks:
        data = task_data[task]
        total_attempts += data['count']
        total_hours += data['time_spent_hours']

        time_spent = f"{data['time_spent_hours']:.2f}h" if data['time_spent_hours'] > 0 else "0h"

        table.add_row(
            str(task_number(task)),
            str(data['count']),
            "Yes" if data['passed'] else "No",
            time_spent
        )

    # Add summary row
    table.add_section()
    table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]{total_attempts}[/bold]",
        "",
        f"[bold]{total_hours:.2f}h[/bold]"
    )

    console.print("\n")
    console.print(table)
    console.print("\n")

    # Additional stats
    console.print(Panel(
        f"[bold cyan]Summary:[/bold cyan]\n"
        f"Total Tasks Attempted: {sum(task_data[task]['count'] > 0 for task in sorted_tasks)}\n"
        f"Total Submissions: {total_attempts}\n"
        f"Total Time Since Start: {total_hours:.2f} hours ({total_hours/24:.1f} days)",
        title="Overall Statistics",
        border_style="green"
    ))


def save_results(
    submissions: Sequence[Dict[str, Any]],
    task_data: Dict[str, Dict[str, Any]],
    filename: Optional[str] = None,
    year: int = CURRENT_YEAR,
) -> None:
    """Save task statistics and a response-free submission timeline."""
    filename = filename or f"submission_stats_{year}.json"
    # Convert datetime objects to strings for JSON serialization
    serializable_task_data = {}
    for task, data in task_data.items():
        serializable_task_data[task] = {
            'count': data['count'],
            'passed': data['passed'],
            'time_spent_hours': data['time_spent_hours'],
            'first_at': data['first_at'].isoformat() if data['first_at'] else None,
            'last_at': data['last_at'].isoformat() if data['last_at'] else None,
            'completed_at': data['completed_at'].isoformat() if data['completed_at'] else None
        }

    results = {
        'schema_version': 2,
        'year': year,
        'total_submissions': len(submissions),
        'task_statistics': serializable_task_data,
        'submission_timeline': [
            {'task': sub['task'], 'at': sub['at']} for sub in submissions
        ]
    }

    filepath = write_json(filename, results)
    console.print(f"[green]Results saved to {filepath}[/green]")


def display_cached(year: int) -> int:
    """Load a saved snapshot for ``year`` and display it. Returns a process exit code."""
    filepath = data_path(f'submission_stats_{year}.json')
    if year == 2025 and not filepath.exists():
        filepath = data_path('submission_stats.json')
    console.print(f"[cyan]Loading results from {filepath}...[/cyan]")
    try:
        with open(filepath, 'r') as f:
            results = json.load(f)
    except FileNotFoundError:
        console.print(f"[red]Error: {filepath} not found. Run without --display to scrape first.[/red]")
        return 1
    except json.JSONDecodeError:
        console.print(f"[red]Error: Invalid JSON in {filepath}[/red]")
        return 1

    task_data = results.get('task_statistics', {})
    if not task_data or not all('passed' in data for data in task_data.values()):
        # Older caches need the original responses to calculate pass/fail.
        submissions = results.get('all_submissions', [])
        if not submissions:
            console.print("[red]No submission statistics found in JSON file![/red]")
            return 1
        console.print("[yellow]Legacy cache contains raw submissions; rerun the scraper to replace it.[/yellow]")
        task_data = analyze_submissions(submissions, year)

    console.print(f"[green]Loaded {results.get('total_submissions', 0)} submissions from file[/green]")
    display_results(task_data)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Scrape NSA Codebreaker submissions')
    parser.add_argument('--display', action='store_true', help='Display results from existing JSON without scraping')
    parser.add_argument('--year', type=int, choices=sorted(SUCCESS_HASHES_BY_YEAR), default=CURRENT_YEAR,
                        help='Challenge year for cached data (live submissions are for the current year)')
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.display and args.year != CURRENT_YEAR:
        parser.error('Live submissions are available only for the current challenge year')

    # If display flag is set, just load and display existing results
    if args.display:
        return display_cached(args.year)

    console.print("[bold cyan]Starting NSA Codebreaker submissions scraper...[/bold cyan]\n")

    try:
        session = login()
    except (ValueError, requests.RequestException) as e:
        console.print(f"[red]Login failed: {e}[/red]")
        return 1

    console.print()
    try:
        submissions = scrape_all_submissions(session)
    except (ValueError, requests.RequestException) as e:
        console.print(f"[red]Could not fetch submissions: {e}[/red]")
        return 1

    if not submissions:
        console.print("[red]No submissions found![/red]")
        return 1

    console.print(f"\n[green]Found {len(submissions)} total submissions[/green]\n")

    # Analyze, display and save
    task_data = analyze_submissions(submissions, args.year)
    display_results(task_data)
    save_results(submissions, task_data, year=args.year)
    return 0


if __name__ == "__main__":
    sys.exit(main())
