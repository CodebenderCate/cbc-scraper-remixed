import scrape_leaderboards as sl


def test_import_does_not_create_data_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import importlib

    importlib.reload(sl)
    assert not (tmp_path / "data").exists()


def test_task_sort_key_orders_variants():
    names = ["Task 5", "Task b1", "Task 6b", "Task 0", "Task a2", "Task 6a", "Task a1"]
    assert sorted(names, key=sl.task_sort_key) == [
        "Task 0", "Task a1", "Task a2", "Task b1", "Task 5", "Task 6a", "Task 6b",
    ]


def test_board_formats():
    assert sl.pre_2022_board_format(["Task 0", "Task 1"]) == [
        (1, 0, "Participants"), (2, 0, "Task 0"), (2, 1, "Task 1"),
    ]
    assert sl.post_2022_board_format(["Task 0", "Task 1"]) == [
        (1, 0, "Participants"), (3, 0, "Task 0"), (4, 0, "Task 1"),
    ]


def test_analyze_participants_handles_commas_and_bad_rows():
    result = sl.analyze_participants([["A", "1,200"], ["B", 3], ["C", "n/a"], ["D"]])
    assert result["total_participants"] == 1203
    assert [s["school"] for s in result["by_school"]] == ["A", "B"]


def test_solvers_column_depends_on_year():
    boards = {"Participants": [], "Task 0": [["A", "5", "2", "x"]]}
    result_2026 = sl.analyze_task_solves_from_individual_boards(boards, 2026)["Task 0"]
    assert result_2026["total_solvers"] == 5
    assert result_2026["total_scorers"] == 2
    result_2020 = sl.analyze_task_solves_from_individual_boards(boards, 2020)["Task 0"]
    assert result_2020["total_solvers"] == 2
    assert result_2020["total_scorers"] == 5


def test_solve_rates_and_colors():
    rates = sl.calculate_solve_rates(
        200, {"Task 0": {"total_solvers": 50, "total_scorers": 100, "schools": []}}
    )
    assert rates["Task 0"]["solve_rate_percent"] == 25.0
    assert rates["Task 0"]["total_scorers"] == 100
    assert rates["Task 0"]["scorer_rate_percent"] == 50.0
    assert sl.solve_rate_color(25) == "green"
    assert sl.solve_rate_color(2) == "yellow"
    assert sl.solve_rate_color(1.99) == "red"


def test_requested_years():
    assert sl.requested_years(None, False) == [None]
    assert sl.requested_years(sl.CURRENT_YEAR, False) == [None]
    assert sl.requested_years(2023, False) == [2023]
    all_years = sl.requested_years(None, True)
    assert all_years[-1] is None and all_years[0] == 2018 and sl.CURRENT_YEAR not in all_years
