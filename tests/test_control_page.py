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
    expect(message(page)).to_have_css("color", "rgb(200, 0, 0)")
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


def test_choose_the_second_of_a_repeated_verse(control, server):
    server.save("John", "3", "16,17,16")
    page = control()
    page.click("#verse-picker")
    page.locator("#verse-option-3").click()
    expect(page.locator("#verse-selector-message")).to_have_text("✓ Selected verse 16")
    expect(page.locator("#next-button")).to_be_disabled()
    expect(page.locator("#prev-button")).to_be_enabled()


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


@pytest.mark.parametrize("path, content", [
    ("", "#current-panel"), ("/display", "#display-content"), ("/expanded", "#expanded-content"),
])
def test_a_change_while_the_page_loads_is_not_missed(new_context, server, path, content):
    server.save("John", "3", "16")
    page = new_context().new_page()

    def change_then_continue(route):
        # The page has its verse by now, but no live connection yet.
        server.save("Genesis", "1", "1")
        route.continue_()

    page.route("**/live.js", change_then_continue)
    page.goto(server.url + path)
    expect(page.locator(content)).to_contain_text("Genesis")


# ---------- Layout and theme ----------

def test_theme_follows_the_device_until_changed(control):
    page = control(color_scheme="dark")
    html = page.locator("html")
    expect(html).to_have_class("dark")
    page.click("#theme-toggle")
    expect(html).not_to_have_class("dark")
    page.reload()
    expect(html).not_to_have_class("dark")


# ---------- Raised and recessed surfaces ----------

THEMES = pytest.mark.parametrize("theme", ["light", "dark"])

# How far an element's shadows reach outwards and inwards, in pixels.
SHADOW_REACH = r"""
  element => {
    const reach = {outer: 0, inner: 0};
    for (const shadow of getComputedStyle(element).boxShadow.split(/,(?![^(]*\))/)) {
      const side = shadow.includes('inset') ? 'inner' : 'outer';
      reach[side] = Math.max(reach[side], parseFloat(shadow.match(/(-?[\d.]+)px/)?.[1] ?? 0));
    }
    return reach;
  }
"""
SURFACES = {
    "raised": "outer > inner",
    "pushed in": "inner > outer && outer > 0",
    "recessed": "inner > 0 && outer === 0",
    "plain": "inner === 0 && outer === 0",
}


def reach(locator):
    return locator.evaluate(SHADOW_REACH)


def expect_surface(locator, surface):
    """Wait for the element to look this way, as changes are animated."""
    locator.page.wait_for_function(
        f"element => {{ const {{outer, inner}} = ({SHADOW_REACH})(element); return {SURFACES[surface]}; }}",
        arg=locator.element_handle(), timeout=5000)


def contrast(first, second):
    """The WCAG contrast between two rgb() colours."""
    def luminance(color):
        parts = [int(part) / 255 for part in re.findall(r"\d+", color)[:3]]
        red, green, blue = (
            part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts)
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue
    darker, lighter = sorted((luminance(first), luminance(second)))
    return (lighter + 0.05) / (darker + 0.05)


def style(locator, name):
    return locator.evaluate("(element, name) => getComputedStyle(element)[name]", name)


@THEMES
def test_buttons_are_raised_and_fields_are_recessed(control, server, theme):
    server.save("John", "3", "14-18")
    page = control(color_scheme=theme)
    for item in (button(page, "Save"), button(page, "Clear"), page.locator("#next-button"), tiles(page).first,
                 page.locator("#theme-toggle"), page.get_by_role("link", name="View Verse", exact=True)):
        expect_surface(item, "raised")
    for selector in ("#book-picker", "#chapter-picker", "#verses", "#verse-picker", "#prev-button"):
        expect_surface(page.locator(selector), "recessed")


@THEMES
def test_a_button_rises_on_hover_and_sinks_while_held(control, server, theme):
    server.save("John", "3", "14-18")
    page = control(color_scheme=theme)
    save = button(page, "Save")
    resting = reach(save)["outer"]
    save.hover()
    page.wait_for_function(f"([element, resting]) => ({SHADOW_REACH})(element).outer > resting",
                           arg=[save.element_handle(), resting], timeout=5000)
    page.mouse.down()
    expect_surface(save, "pushed in")
    page.mouse.up()
    expect_surface(save, "raised")


def test_a_button_sinks_once_it_is_disabled(control, server):
    server.save("John", "3", "14-15")
    page = control()
    following = page.locator("#next-button")
    expect_surface(following, "raised")
    following.click()
    expect(following).to_be_disabled()
    expect_surface(following, "recessed")


@THEMES
def test_dropdown_options_show_which_is_chosen_and_which_is_hovered(control, theme):
    page = control(color_scheme=theme)
    page.fill("#book-picker", "john")
    page.press("#book-picker", "ArrowDown")
    options = page.locator("#book-options [data-value]:visible")
    options.nth(2).hover()
    expect_surface(page.locator("#book-options"), "raised")
    for index, surface in enumerate(["recessed", "plain", "raised", "plain"]):
        expect_surface(options.nth(index), surface)


@THEMES
def test_keyboard_focus_is_easy_to_see(control, theme):
    page = control(color_scheme=theme)
    background = style(page.locator("body"), "backgroundColor")
    page.focus("#book-picker")
    page.keyboard.press("Tab")
    for item in (button(page, "Save"), button(page, "Clear"), page.locator("#theme-toggle")):
        expect(item).to_be_focused()
        assert (style(item, "outlineStyle"), style(item, "outlineWidth")) == ("solid", "2px")
        assert not style(item, "outlineColor").startswith("rgba"), "the ring is see-through"
        assert contrast(style(item, "outlineColor"), background) >= 3
        page.keyboard.press("Tab")


@THEMES
def test_status_colours_are_readable(control, theme):
    page = control(color_scheme=theme)
    background = style(page.locator("body"), "backgroundColor")
    assert contrast(style(button(page, "Clear"), "color"), background) >= 4.5
    fill(page, "John", "3", "16")
    for verses, text in (("16", "Saved"), ("5-3", "Invalid")):
        page.fill("#verses", verses)
        button(page, "Save").click()
        expect(message(page)).to_contain_text(text)
        assert contrast(style(message(page), "color"), background) >= 4.5


# The visible elements with text of their own, and whether each has a text shadow.
TEXT_SHADOWS = """
  [...document.body.querySelectorAll('*')]
    .filter(item => item.checkVisibility() && !item.matches('script, style') && (item.matches('input') ||
      [...item.childNodes].some(node => node.nodeType === Node.TEXT_NODE && node.data.trim())))
    .map(item => [item.outerHTML.slice(0, 120), getComputedStyle(item).textShadow !== 'none'])
"""


@THEMES
def test_all_text_is_embossed_on_the_control_page_only(control, new_page, server, theme):
    server.save("John", "3", "14-18")
    page = control(color_scheme=theme)
    button(page, "Save").click()
    expect(message(page)).to_contain_text("Saved")
    page.click("#book-picker")
    found = page.evaluate(TEXT_SHADOWS)
    assert len(found) > 80
    assert [item for item, embossed in found if not embossed] == []
    for path in ("/display", "/expanded"):
        found = new_page(server.url + path, color_scheme=theme).evaluate(TEXT_SHADOWS)
        assert found and not any(embossed for _, embossed in found)


@pytest.mark.parametrize("width, beside", [(1440, True), (1280, True), (1279, False), (1024, False), (375, False)])
def test_history_sits_beside_or_below_the_controls(control, server, width, beside):
    server.save("Psalms", "119", "1-3, 5-9, 11-15, 17-25, 30-45, 50-61, 70-85, 90-101")
    page = control(viewport={"width": width, "height": 900})
    history = page.locator("#history-heading").bounding_box()
    form = page.locator("#select-heading").bounding_box()
    if beside:
        assert history["x"] < form["x"] and abs(history["y"] - form["y"]) < 5
    else:
        assert history["y"] > form["y"] + 300
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "the page scrolls sideways"


@pytest.mark.parametrize("width", [320, 375])
def test_phones_do_not_scroll_sideways_with_a_wide_font(control, server, width):
    server.save("John", "3", "14-18")
    page = control(viewport={"width": width, "height": 900})
    # Stands in for the wide fonts of some systems, used when the web font does not load.
    page.add_style_tag(content="h1, #expanded-panel form * { letter-spacing: 0.15em }")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
