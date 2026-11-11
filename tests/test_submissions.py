import hashlib
import json

import pytest

import common
import scrape_submissions as ss


def test_task_number():
    assert ss.task_number("task7") == 7


def test_parse_timestamp_assumes_utc():
    assert ss.parse_timestamp("2026-01-01T00:00:00").utcoffset().total_seconds() == 0
    assert ss.parse_timestamp("2026-01-01T00:00:00Z").utcoffset().total_seconds() == 0


def test_completion_timestamp_uses_hash(monkeypatch):
    response = "Correct!"
    monkeypatch.setitem(
        ss.SUCCESS_HASHES_BY_YEAR[2026], "task0", hashlib.sha256(response.encode()).hexdigest()
    )
    subs = [
        {"at": "2026-01-02T00:00:00Z", "response": response},
        {"at": "2026-01-01T00:00:00Z", "response": "nope"},
        {"at": "2026-01-03T00:00:00Z", "response": response},
    ]
    assert ss.completion_timestamp("task0", subs, 2026) == ss.parse_timestamp("2026-01-02T00:00:00Z")
    assert not ss.check_task_passed("task0", subs[1:2], 2026)


def test_analyze_adds_next_task_after_pass(monkeypatch):
    monkeypatch.setitem(
        ss.SUCCESS_HASHES_BY_YEAR[2026], "task0", hashlib.sha256(b"ok").hexdigest()
    )
    subs = [{"task": "task0", "at": "2026-01-01T00:00:00Z", "response": "ok"}]
    data = ss.analyze_submissions(subs, 2026)
    assert set(data) == {"task0", "task1"}
    assert data["task0"]["passed"] and not data["task1"]["passed"]


def test_save_results_omits_responses(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path / "data")
    subs = [{"task": "task0", "at": "2026-01-01T00:00:00Z", "response": "secret", "answer": "x"}]
    data = ss.analyze_submissions(subs, 2026)
    ss.save_results(subs, data, year=2026)
    saved = (tmp_path / "data" / "submission_stats_2026.json").read_text()
    assert "secret" not in saved
    assert json.loads(saved)["total_submissions"] == 1


def test_display_missing_file_returns_nonzero(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path / "data")
    assert ss.main(["--display"]) == 1


def test_main_rejects_live_scrape_of_old_year():
    with pytest.raises(SystemExit):
        ss.main(["--year", "2025"])
