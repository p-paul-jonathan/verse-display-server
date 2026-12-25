"""The control page in a real browser."""
import re

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.browser


def fill(page, book, chapter, verses):
    page.fill("#book-picker", book)
    page.locator("#book-options").get_by_role("option", name=re.compile(f"^{book} ")).click()
    page.fill("#chapter-picker", chapter)
    page.press("#chapter-picker", "Enter")
    page.fill("#verses", verses)


def expect_form(page, book, chapter, verses):
    expect(page.locator("#book-picker")).to_have_value(book)
    expect(page.locator("#chapter-picker")).to_have_value(chapter)
    expect(page.locator("#verses")).to_have_value(verses)


def message(page):
    return page.locator("#message")


def verse(page):
    return page.locator("#current-verse-value")


def tiles(page):
    return page.locator("#history-panel button")


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


# ---------- Choosing a verse ----------

def test_choose_and_save(control):
    page = control()
    page.evaluate("window.notReloaded = true")
    fill(page, "John", "3", "14-18")
    button(page, "Save").click()
    expect(message(page)).to_have_text("✅ Saved: John | यूहन्ना 3:14-18")
    expect(page.locator("#current-panel")).to_contain_text("Current: John | यूहन्ना 3:14-18")
    expect(verse(page)).to_have_text("14")
    expect(tiles(page)).to_have_count(1)
    assert page.evaluate("window.notReloaded")


def test_fields_unlock_once_a_book_is_chosen(control):
    page = control()
    for field in ("#chapter-picker", "#verses"):
        expect(page.locator(field)).to_be_disabled()
    page.fill("#book-picker", "Jude")
    page.press("#book-picker", "Enter")
    for field in ("#chapter-picker", "#verses"):
        expect(page.locator(field)).to_be_enabled()


@pytest.mark.parametrize("search, matches", [
    ("john", ["John", "1 John", "2 John", "3 John"]),
    ("उत्पत्ति", ["Genesis"]),
    ("zzz", []),
])
def test_book_search(control, search, matches):
    page = control()
    page.fill("#book-picker", search)
    options = page.locator("#book-options [data-value]:visible")
    expect(options).to_have_count(len(matches))
    assert options.evaluate_all("items => items.map(item => item.dataset.value)") == matches
    expect(page.get_by_text("No matching books found.")).to_be_visible(visible=not matches)


def test_picker_with_the_keyboard(control):
    page = control()
    page.fill("#book-picker", "john")
    page.press("#book-picker", "ArrowDown")
    page.press("#book-picker", "ArrowDown")
    page.press("#book-picker", "Enter")
    expect(page.locator("#book-picker")).to_have_value(re.compile("^1 John"))


@pytest.mark.parametrize("leave", ["Escape", "outside"])
def test_leaving_a_search_restores_the_book(control, server, leave):
    server.save("John", "3", "16")
    page = control()
    page.fill("#book-picker", "gen")
    if leave == "Escape":
        page.press("#book-picker", "Escape")
    else:
        page.locator("h1").click()
    expect(page.locator("#book-options")).to_be_hidden()
    expect_form(page, "John | यूहन्ना", "3", "16")


def test_only_the_chapters_of_the_book_are_offered(control):
    page = control()
    page.fill("#book-picker", "Ruth")
    page.press("#book-picker", "Enter")
    page.click("#chapter-picker")
    chapters = page.locator("#chapter-options [data-value]:visible")
    assert chapters.evaluate_all("items => items.map(item => item.dataset.value)") == ["", "1", "2", "3", "4"]


def test_a_typed_chapter_is_kept_on_tab(control):
    page = control()
    page.fill("#book-picker", "Ruth")
    page.press("#book-picker", "Enter")
    page.click("#chapter-picker")
    page.keyboard.type("3")
    page.keyboard.press("Tab")
    expect(page.locator("#chapter-picker")).to_have_value("3")
    expect(page.locator("#verse-limit")).to_have_text("(1–18)")


def test_changing_the_book_or_chapter_clears_what_follows(control, server):
    server.save("John", "3", "16")
    page = control()
    page.fill("#chapter-picker", "4")
    page.press("#chapter-picker", "Enter")
    expect_form(page, "John | यूहन्ना", "4", "")
    page.fill("#book-picker", "Jude")
    page.press("#book-picker", "Enter")
    expect_form(page, "Jude | यहूदा", "", "")


def test_verses_past_the_end_are_lowered(control):
    page = control()
    fill(page, "John", "3", "30-99")
    page.press("#verses", "Tab")
    expect(page.locator("#verses")).to_have_value("30-36")


def test_rejected_input_is_shown_as_an_error(control):
    page = control()
    fill(page, "John", "3", "5-3")
    button(page, "Save").click()
    expect(message(page)).to_have_text("⚠️ Invalid verse range: 5-3")
    expect(message(page)).to_have_css("color", "rgb(248, 0, 0)")
    expect_form(page, "John | यूहन्ना", "3", "5-3")


def test_clear(control, server):
    server.save("John", "3", "16")
    page = control()
    button(page, "Clear").click()
    expect(message(page)).to_have_text("🧹 Cleared current selection.")
    expect_form(page, "", "", "")
    expect(page.get_by_text("Expanded View Controls")).to_be_hidden()
    expect(tiles(page)).to_have_count(1)


def test_a_saved_selection_is_there_on_load(control, server):
    server.save("John", "3", "14-18")
    expect_form(control(), "John | यूहन्ना", "3", "14-18")


@pytest.mark.parametrize("link, path", [("View Verse", "/display"), ("View Expanded Verse", "/expanded")])
def test_view_links_open_a_new_tab(control, server, link, path):
    server.save("John", "3", "16")
    page = control()
    with page.expect_popup() as popup:
        page.get_by_role("link", name=link, exact=True).click()
    assert popup.value.url == server.url + path


# ---------- History ----------

def test_a_history_tile_fills_the_form_and_saves(control, server):
    server.save("Romans", "8", "28, 31-39")
    server.save("John", "3", "16")
    page = control()
    tiles(page).nth(1).click()
    expect(message(page)).to_have_text("✅ Saved: Romans | रोमियों 8:28, 31-39")
    expect_form(page, "Romans | रोमियों", "8", "28, 31-39")
    expect(tiles(page).first).to_contain_text("Romans")
    expect(tiles(page)).to_have_count(2)


def test_a_history_tile_wins_over_a_half_typed_book(control, server):
    server.save("Romans", "8", "28")
    server.save("John", "3", "16")
    page = control()
    page.fill("#book-picker", "gen")
    tiles(page).nth(1).click()
    expect(message(page)).to_have_text("✅ Saved: Romans | रोमियों 8:28")
    expect_form(page, "Romans | रोमियों", "8", "28")


# ---------- Stepping through verses ----------

def test_prev_and_next(control, server):
    server.save("John", "3", "14-16")
    page = control()
    previous, following = page.locator("#prev-button"), page.locator("#next-button")
    expect(previous).to_be_disabled()
    following.click()
    expect(verse(page)).to_have_text("15")
    expect(previous).to_be_enabled()
    following.click()
    expect(verse(page)).to_have_text("16")
    expect(following).to_be_disabled()
    previous.click()
    expect(verse(page)).to_have_text("15")
    expect(following).to_be_enabled()


def test_a_single_verse_has_no_prev_or_next(control, server):
    server.save("John", "3", "16")
    page = control()
    expect(page.locator("#prev-button")).to_be_disabled()
    expect(page.locator("#next-button")).to_be_disabled()


def test_quick_taps_all_count(control, server):
    server.save("Psalms", "119", "1-20")
    page = control()
    page.evaluate("for (let i = 0; i < 6; i++) document.getElementById('next-button').click()")
    expect(verse(page)).to_have_text("7")


def test_choose_a_specific_verse(control, server):
    server.save("John", "3", "14-18")
    page = control()
    page.fill("#verse-picker", "17")
    page.press("#verse-picker", "Enter")
    expect(verse(page)).to_have_text("17")
    expect(page.locator("#verse-selector-message")).to_have_text("✓ Selected verse 17")
    page.locator("#next-button").click()
    expect(verse(page)).to_have_text("18")


@pytest.mark.xfail(reason="Known bug: choosing a repeated verse goes to its first place in the list")
def test_choose_the_second_of_a_repeated_verse(control, server):
    server.save("John", "3", "16,17,16")
    page = control()
    page.click("#verse-picker")
    page.locator("#verse-option-3").click()
    expect(page.locator("#verse-selector-message")).to_have_text("✓ Selected verse 16")
    expect(page.locator("#next-button")).to_be_disabled(timeout=1000)


# ---------- Staying in sync ----------

def test_another_device_updates_the_page(control, server):
    page = control()
    server.save("John", "3", "14-18")
    expect_form(page, "John | यूहन्ना", "3", "14-18")
    expect(tiles(page)).to_have_count(1)
    server.post("next_verse")
    expect(verse(page)).to_have_text("15")
    server.post("clear")
    expect_form(page, "", "", "")


def test_another_device_does_not_overwrite_typing(control, server):
    server.save("John", "3", "16")
    page = control()
    page.fill("#verses", "20")
    server.save("Genesis", "1", "1")
    expect(page.locator("#current-panel")).to_contain_text("Genesis")
    expect_form(page, "John | यूहन्ना", "3", "20")


def test_the_page_reports_a_lost_server_and_recovers(new_page, own_server):
    own_server.save("John", "3", "14-18")
    page = new_page(own_server.url)
    own_server.stop()
    page.locator("#next-button").click()
    expect(message(page)).to_have_text("⚠️ Could not reach the server. Please try again.")
    expect(verse(page)).to_have_text("14")
    own_server.start()
    own_server.post("next_verse")
    # The page waits up to a few seconds between attempts to reconnect.
    expect(verse(page)).to_have_text("15", timeout=20000)


@pytest.mark.xfail(reason="Known bug: a change made while the page is still loading is missed")
def test_a_change_while_the_page_loads_is_not_missed(new_context, server):
    server.save("John", "3", "16")
    page = new_context().new_page()

    def change_then_continue(route):
        # The page has its verse by now, but no live connection yet.
        server.save("Genesis", "1", "1")
        route.continue_()

    page.route("**/live.js", change_then_continue)
    page.goto(server.url)
    expect(page.locator("#current-panel")).to_contain_text("Genesis", timeout=2000)


# ---------- Layout and theme ----------

def test_theme_follows_the_device_until_changed(control):
    page = control(color_scheme="dark")
    html = page.locator("html")
    expect(html).to_have_class("dark")
    page.click("#theme-toggle")
    expect(html).not_to_have_class("dark")
    page.reload()
    expect(html).not_to_have_class("dark")


STEP_ROW = "#expanded-panel form > div:first-child"


@pytest.mark.parametrize("width, beside", [(1440, True), (1280, True), (1279, False), (1024, False), (375, False)])
def test_history_sits_beside_or_below_the_controls(control, server, width, beside):
    server.save("Psalms", "119", "1-3, 5-9, 11-15, 17-25, 30-45, 50-61, 70-85, 90-101")
    page = control(viewport={"width": width, "height": 900})
    # Text that cannot wrap depends on the system's fonts; see the next test.
    page.add_style_tag(content=f"h1, {STEP_ROW} * {{ font-size: 0.7rem !important }}")
    history = page.locator("#history-heading").bounding_box()
    form = page.locator("#select-heading").bounding_box()
    if beside:
        assert history["x"] < form["x"] and abs(history["y"] - form["y"]) < 5
    else:
        assert history["y"] > form["y"] + 300
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "the page scrolls sideways"


@pytest.mark.xfail(reason="Known bug: some text cannot wrap, so a wide system font makes phones scroll sideways")
@pytest.mark.parametrize("wide", ["h1", STEP_ROW], ids=["title", "prev and next"])
def test_phones_do_not_scroll_sideways_with_a_wide_font(control, server, wide):
    server.save("John", "3", "14-18")
    page = control(viewport={"width": 375, "height": 900})
    page.add_style_tag(content=f"{wide} {{ letter-spacing: 0.15em }}")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
