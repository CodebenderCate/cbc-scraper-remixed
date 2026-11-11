import pytest
import requests

import common


def make_response(text):
    response = requests.Response()
    response._content = text.encode()
    response.url = "https://example.test/page"
    return response


def test_extract_csrf_token_found():
    page = "xhr.setRequestHeader('X-CSRFToken', \"abc123\")"
    assert common.extract_csrf_token(make_response(page)) == "abc123"


def test_extract_csrf_token_missing():
    with pytest.raises(ValueError, match="No CSRF token"):
        common.extract_csrf_token(make_response("<html></html>"))


def test_write_json_creates_data_dir_lazily(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path / "data")
    assert not (tmp_path / "data").exists()
    path = common.write_json("x.json", {"a": 1})
    assert path.read_text().strip().startswith("{")
