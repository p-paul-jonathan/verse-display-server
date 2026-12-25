"""Saving, clearing and stepping through a selection."""
import json
from pathlib import Path

import pytest


# ---------- Verse input ----------

@pytest.mark.parametrize("text, expected", [
    ("16", [16]),
    ("1,3,5", [1, 3, 5]),
    ("14-18", [14, 15, 16, 17, 18]),
    ("4-4", [4]),
    ("1-3, 9, 12-14", [1, 2, 3, 9, 12, 13, 14]),
    (" 3 - 5 ", [3, 4, 5]),
    ("9,2", [9, 2]),
])
def test_verse_input(save, text, expected):
    state = save(verses=text)
    assert not state["error"]
    assert state["selection"]["verse_array"] == expected


@pytest.mark.parametrize("text, expected", [
    ("99", [36]),
    ("34-99", [34, 35, 36]),
    ("50-60", [36]),
    ("1,999999999999", [1, 36]),
])
def test_verses_past_the_end_of_the_chapter_become_the_last_verse(save, text, expected):
    assert save(verses=text)["selection"]["verse_array"] == expected


@pytest.mark.parametrize("fields, message", [
    ({"book": ""}, "Please choose a book."),
    ({"book": "Hezekiah"}, "Please choose a book."),
    ({"chapter": ""}, "Choose a chapter from 1 to 21 for John."),
    ({"chapter": "0"}, "Choose a chapter from 1 to 21 for John."),
    ({"chapter": "22"}, "Choose a chapter from 1 to 21 for John."),
    ({"chapter": "three"}, "Choose a chapter from 1 to 21 for John."),
    ({"verses": ""}, "Please enter a verse."),
    ({"verses": "   "}, "Please enter a verse."),
    ({"verses": "0"}, "Verse numbers start at 1."),
    ({"verses": "0-4"}, "Verse numbers start at 1."),
    ({"verses": "5-3"}, "Invalid verse range: 5-3"),
])
def test_rejected_input_explains_why(save, fields, message):
    state = save(**fields)
    assert state["error"]
    assert state["message"] == f"⚠️ {message}"


@pytest.mark.parametrize("text", ["1,", ",1", "1,,2", "-", "1-", "-5", "1-2-3", "1 2", "abc", "1;2"])
def test_unreadable_verses_are_rejected(save, text):
    save(verses="16")
    state = save(verses=text)
    assert state["error"]
    assert state["message"] == "⚠️ Enter verses like 1, 2-5, 10."
    assert state["selection"]["verses"] == "16"


def test_a_missing_field_is_rejected(act):
    assert act("submit")["error"]
    assert act("submit", book="John", chapter="3")["error"]


# ---------- Saving ----------

def test_saved_selection(save):
    state = save()
    assert state["selection"] == {
        "book_en": "John", "book_hi": "यूहन्ना", "chapter": "3", "verses": "14-18",
        "verse_array": [14, 15, 16, 17, 18], "verse_array_index": 0,
    }
    assert state["message"] == "✅ Saved: John | यूहन्ना 3:14-18"


def test_selection_is_kept_on_disk_as_readable_text(app, save):
    save()
    text = Path(app.CACHE_PATH).read_text(encoding="utf-8")
    assert "यूहन्ना" in text
    assert app.load_selection() == json.loads(text)


def test_rejected_input_changes_nothing(app, save):
    save()
    before = app.load_selection(), app.load_history()
    save(chapter="99")
    assert (app.load_selection(), app.load_history()) == before


def test_saving_again_starts_from_the_first_verse(act, save):
    save()
    act("next_verse")
    assert save()["selection"]["verse_array_index"] == 0


def test_clear(app, act, save):
    save()
    state = act("clear")
    assert state["selection"] is None
    assert state["message"] == "🧹 Cleared current selection."
    assert not app.load_selection()
    assert len(app.load_history()["verses"]) == 1


def test_clear_with_nothing_saved(act):
    assert not act("clear")["error"]


@pytest.mark.parametrize("content", ["", "  \n", "{not json"])
def test_damaged_state_files_are_treated_as_empty(app, client, save, content):
    for path in (app.CACHE_PATH, app.HISTORY_PATH):
        Path(path).write_text(content, encoding="utf-8")
    for path in ("/", "/display", "/expanded"):
        assert client.get(path).status_code == 200
    assert not save()["error"]


# ---------- Stepping through verses ----------

def current_verse(state):
    selection = state["selection"]
    return selection["verse_array"][selection["verse_array_index"]]


def test_next_and_previous(act, save):
    save(verses="2,5,9")
    assert [current_verse(act(action)) for action in (
        "next_verse", "next_verse", "prev_verse", "prev_verse")] == [5, 9, 5, 2]


def test_next_and_previous_stop_at_the_ends(act, save):
    save(verses="2,5")
    assert current_verse(act("prev_verse")) == 2
    act("next_verse")
    assert current_verse(act("next_verse")) == 5


@pytest.mark.parametrize("action", ["next_verse", "prev_verse"])
def test_stepping_with_nothing_saved(act, action):
    state = act(action)
    assert state["selection"] is None and not state["error"]


def test_choose_a_verse(app, act, save):
    save()
    assert current_verse(act("select_verse", verse="17")) == 17
    assert app.load_selection()["verse_array_index"] == 3


@pytest.mark.parametrize("verse, message", [
    ("", "Please select a verse."),
    ("30", "Verse 30 is not in the current selection."),
    ("x", "Verse x is not in the current selection."),
])
def test_choosing_a_verse_outside_the_selection(act, save, verse, message):
    save()
    act("next_verse")
    state = act("select_verse", verse=verse)
    assert state["message"] == f"⚠️ {message}"
    assert current_verse(state) == 15


@pytest.mark.parametrize("index, expected", [
    ("2", 2),
    ("0", 0),
    # Not a place where verse 16 is, for example because the selection has changed since.
    ("1", 0), ("9", 0), ("-1", 0), ("x", 0), ("", 0),
])
def test_choosing_a_repeated_verse(act, save, index, expected):
    save(verses="16,17,16")
    act("next_verse")
    state = act("select_verse", verse="16", verse_index=index)
    assert state["selection"]["verse_array_index"] == expected


def test_choosing_a_verse_with_nothing_saved(act):
    assert act("select_verse", verse="1")["message"] == "⚠️ No verse selection available."


def test_unknown_action_changes_nothing(app, act, save):
    save()
    before = app.load_selection()
    act("explode")
    assert app.load_selection() == before


# ---------- History ----------

def history(app):
    return [f"{item['book_en']} {item['chapter']}:{item['verses']}" for item in app.load_history()["verses"]]


def test_history_is_newest_first(app, save):
    save("Genesis", "1", "1")
    save("John", "3", "16")
    assert history(app) == ["John 3:16", "Genesis 1:1"]


def test_history_moves_a_repeat_to_the_top(app, save):
    for chapter in ("1", "2", "3"):
        save("Genesis", chapter, "1")
    save("Genesis", "1", "1")
    assert history(app) == ["Genesis 1:1", "Genesis 3:1", "Genesis 2:1"]


def test_history_keeps_the_same_chapter_with_other_verses(app, save):
    save(verses="16")
    save(verses="17")
    assert history(app) == ["John 3:17", "John 3:16"]


def test_history_drops_the_oldest(app, save):
    for chapter in range(1, app.HISTORY_LIMIT + 3):
        save("Genesis", str(chapter), "1")
    assert history(app) == [f"Genesis {chapter}:1" for chapter in range(app.HISTORY_LIMIT + 2, 2, -1)]


def test_a_repeat_does_not_push_anything_out_of_a_full_history(app, save):
    for chapter in range(1, app.HISTORY_LIMIT + 1):
        save("Genesis", str(chapter), "1")
    save("Genesis", "1", "1")
    assert len(history(app)) == app.HISTORY_LIMIT
    assert history(app)[0] == "Genesis 1:1"


def test_stepping_and_rejected_input_leave_history_alone(app, act, save):
    save()
    act("next_verse")
    act("select_verse", verse="18")
    save(verses="0")
    assert history(app) == ["John 3:14-18"]
