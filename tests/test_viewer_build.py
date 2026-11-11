import build_viewer


def test_viewer_embeds_current_userscript_logic():
    html = (build_viewer.BROWSER / "viewer.html").read_text()
    core = (build_viewer.BROWSER / "cbc-stats.user.js").read_text()
    assert build_viewer.embedded_block(core) in html, "run: python build_viewer.py"


def test_viewer_is_self_contained():
    html = (build_viewer.BROWSER / "viewer.html").read_text()
    assert '<script src=' not in html
    assert "<link" not in html


def test_pages_copy_is_identical():
    viewer = (build_viewer.BROWSER / "viewer.html").read_text()
    assert build_viewer.PAGES.read_text() == viewer, "run: python build_viewer.py"
