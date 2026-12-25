"""What the server sends for each page."""
import re

import pytest

from helpers import AS_STATE

PAGES = ["/", "/display", "/expanded"]


def button(markup, name):
    return re.search(rf'<button[^>]*id="{name}-button"[^>]*>', markup)[0]


@pytest.mark.parametrize("path", PAGES)
@pytest.mark.parametrize("has_selection", [False, True])
def test_pages_load(client, save, path, has_selection):
    if has_selection:
        save()
    response = client.get(path)
    assert response.status_code == 200
    assert response.mimetype == "text/html"


@pytest.mark.parametrize("path", PAGES)
def test_pages_use_only_local_scripts_and_styles(client, path):
    page = client.get(path).text
    assert not re.search(r'<script[^>]+src="https?:', page)
    files = re.findall(r'(?:src|href)="(/static/[^"]+)"', page)
    assert "/static/app.css" in files and "/static/live.js" in files
    for file in files:
        assert client.get(file).status_code == 200, file


@pytest.mark.parametrize("path", PAGES)
def test_pages_connect_to_the_configured_websocket_port(app, client, monkeypatch, path):
    monkeypatch.setattr(app, "WEBSOCKET_PORT", 6789)
    assert "6789" in client.get(path).text


def test_control_page_state_has_only_what_changes(client, save):
    save()
    state = client.get("/", headers=AS_STATE).json
    assert set(state) == {"selection", "message", "error", "panels"}
    assert set(state["panels"]) == {"current", "expanded", "history"}
    assert not any("<html" in panel for panel in state["panels"].values())


def test_control_page_with_nothing_saved(client):
    state = client.get("/", headers=AS_STATE).json
    assert state["selection"] is None
    assert "Saved verses will appear here." in state["panels"]["history"]
    assert not state["panels"]["current"].strip()
    assert not state["panels"]["expanded"].strip()


@pytest.mark.parametrize("verse, previous_disabled, next_disabled", [
    ("14", True, False), ("16", False, False), ("18", False, True),
])
def test_prev_and_next_are_disabled_at_the_ends(act, save, verse, previous_disabled, next_disabled):
    save()
    markup = act("select_verse", verse=verse)["panels"]["expanded"]
    assert bool(re.search(r"\sdisabled\s", button(markup, "prev"))) == previous_disabled
    assert bool(re.search(r"\sdisabled\s", button(markup, "next"))) == next_disabled


def test_reference_display(client, save):
    save()
    markup = client.get("/display", headers=AS_STATE).json["html"]
    assert all(text in markup for text in ("John", "यूहन्ना", "3:14-18"))


def test_expanded_view_follows_the_current_verse(act, client, save):
    save()
    act("select_verse", verse="16")
    markup = client.get("/expanded", headers=AS_STATE).json["html"]
    assert all(text in markup for text in ("loved the world", "अनन्त जीवन", "3:16"))
    assert "3:14" not in markup


@pytest.mark.parametrize("path", ["/display", "/expanded"])
def test_presentation_pages_are_blank_after_clear(act, client, save, path):
    save()
    act("clear")
    assert not client.get(path, headers=AS_STATE).json["html"].strip()


def test_submitted_text_is_escaped(client):
    page = client.post("/", data={"action": "submit", "book": "John", "chapter": "3",
                                  "verses": "<script>alert(1)</script>"}).text
    assert "<script>alert" not in page


def test_form_still_works_without_scripts(client):
    page = client.post("/", data={"action": "submit", "book": "John", "chapter": "3", "verses": "16"}).text
    assert "<!DOCTYPE html>" in page and "✅ Saved: John" in page


def test_unknown_page(client):
    assert client.get("/nothing-here").status_code == 404


def test_requests_and_actions_are_logged(client, save, caplog):
    with caplog.at_level("INFO"):
        save()
        save(verses="0")
    text = caplog.text
    assert "Started POST /" in text and "Completed 200 OK /" in text
    assert "Action 'submit' succeeded" in text and "Action 'submit' rejected" in text
