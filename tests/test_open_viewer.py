import open_viewer


def test_viewer_exists_and_url_printed(capsys):
    assert open_viewer.VIEWER.is_file()
    assert open_viewer.main(["--no-open"]) == 0
    assert capsys.readouterr().out.strip().startswith("file://")


def test_opens_browser(monkeypatch):
    opened = []
    monkeypatch.setattr(open_viewer.webbrowser, "open", lambda url: opened.append(url) or True)
    assert open_viewer.main([]) == 0
    assert opened and opened[0].endswith("browser/viewer.html")


def test_reports_failure_when_no_browser(monkeypatch):
    monkeypatch.setattr(open_viewer.webbrowser, "open", lambda url: False)
    assert open_viewer.main([]) == 1
