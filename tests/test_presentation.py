"""The reference display and expanded view in a real browser."""
import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.browser

PANELS = {"/display": "#display-content", "/expanded": "#expanded-content"}
SCREEN = {"width": 1280, "height": 720}
both_pages = pytest.mark.parametrize("path", PANELS)


@pytest.fixture
def show(new_page, server):
    def open_presentation(path):
        page = new_page(server.url + path, viewport=SCREEN)
        return page, page.locator(PANELS[path])
    return open_presentation


def drag(page, start, by):
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(start[0] + by[0], start[1] + by[1], steps=4)
    page.mouse.up()


def resize(page, panel, handle, by):
    box = panel.locator(f'[data-resize-handle="{handle}"]').bounding_box()
    drag(page, (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2), by)


def move(page, panel, by):
    box = panel.bounding_box()
    page.keyboard.down("Alt")
    drag(page, (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2), by)
    page.keyboard.up("Alt")


def assert_box(panel, **expected):
    box = panel.bounding_box()
    assert {key: box[key] for key in expected} == pytest.approx(expected, abs=1.5)


def expect_text_to_fit(page, panel):
    """Wait for the text to be inside the panel; it is resized a moment after the panel."""
    page.wait_for_function("""panel => {
      const outer = panel.getBoundingClientRect();
      return [...panel.querySelectorAll('[data-fit-text]')].every(element => {
        const inner = element.getBoundingClientRect();
        return inner.left >= outer.left - 1 && inner.right <= outer.right + 1
          && inner.top >= outer.top - 1 && inner.bottom <= outer.bottom + 1;
      });
    }""", arg=panel.element_handle(), timeout=5000)


# ---------- Content ----------

@both_pages
def test_follows_the_control_page_without_reloading(show, server, path):
    page, panel = show(path)
    page.evaluate("window.notReloaded = true")
    expect(panel).to_be_hidden()
    server.save("John", "3", "16")
    expect(panel).to_contain_text("यूहन्ना")
    server.save("Genesis", "1", "1")
    expect(panel).to_contain_text("Genesis")
    server.post("clear")
    expect(panel).to_be_hidden()
    assert page.evaluate("window.notReloaded")


def test_expanded_view_steps_through_verses(show, server):
    server.save("John", "3", "14-18")
    _, panel = show("/expanded")
    expect(panel).to_contain_text("Moses")
    server.post("next_verse")
    server.post("next_verse")
    expect(panel).to_contain_text("God so loved the world")
    expect(panel).to_contain_text("अनन्त जीवन")
    expect(panel).to_contain_text("3:16")


def test_catches_up_after_a_server_restart(new_page, own_server):
    page = new_page(own_server.url + "/display", viewport=SCREEN)
    own_server.stop()
    own_server.start()
    own_server.save("John", "3", "16")
    expect(page.locator("#display-content")).to_contain_text("3:16", timeout=20000)


# ---------- Panel ----------

@both_pages
def test_outline_shows_only_while_alt_is_held(show, server, path):
    server.save("John", "3", "16")
    page, panel = show(path)
    outline = "rgb(74, 222, 128)"
    expect(panel).not_to_have_css("border-top-color", outline)
    page.keyboard.down("Alt")
    expect(panel).to_have_css("border-top-color", outline)
    page.keyboard.up("Alt")
    expect(panel).not_to_have_css("border-top-color", outline)


@both_pages
def test_move_resize_and_remember(show, server, path):
    server.save("John", "3", "16")
    page, panel = show(path)
    before = panel.bounding_box()
    resize(page, panel, "se", (-300, -200))
    assert_box(panel, x=before["x"], y=before["y"], width=before["width"] - 300, height=before["height"] - 200)
    move(page, panel, (120, 90))
    expected = {"x": before["x"] + 120, "y": before["y"] + 90,
                "width": before["width"] - 300, "height": before["height"] - 200}
    assert_box(panel, **expected)
    page.reload()
    assert_box(panel, **expected)
    server.save("Genesis", "1", "1")
    expect(panel).to_contain_text("Genesis")
    assert_box(panel, **expected)


@pytest.mark.parametrize("handle", ["n", "ne", "e", "se", "s", "sw", "w", "nw"])
def test_every_edge_and_corner_resizes(show, server, handle):
    server.save("John", "3", "16")
    page, panel = show("/display")
    resize(page, panel, "se", (-300, -200))
    move(page, panel, (100, 100))
    box = panel.bounding_box()
    resize(page, panel, handle, (40, 30))
    assert_box(
        panel,
        x=box["x"] + (40 if "w" in handle else 0),
        y=box["y"] + (30 if "n" in handle else 0),
        width=box["width"] + (40 if "e" in handle else -40 if "w" in handle else 0),
        height=box["height"] + (30 if "s" in handle else -30 if "n" in handle else 0),
    )


def test_dragging_without_alt_does_nothing(show, server):
    server.save("John", "3", "16")
    page, panel = show("/display")
    resize(page, panel, "se", (-300, -200))
    box = panel.bounding_box()
    drag(page, (400, 200), (100, 100))
    assert panel.bounding_box() == box


def test_panel_stays_on_screen_and_above_its_smallest_size(show, server):
    server.save("John", "3", "16")
    page, panel = show("/display")
    resize(page, panel, "se", (-2000, -2000))
    assert_box(panel, width=320, height=256)
    move(page, panel, (3000, 3000))
    assert_box(panel, x=SCREEN["width"] - 320, y=SCREEN["height"] - 256)
    page.set_viewport_size({"width": 800, "height": 500})
    page.wait_for_function("document.getElementById('display-content').offsetLeft <= 480")
    assert_box(panel, x=480, y=244)


def test_layouts_are_separate(show, server, new_page):
    server.save("John", "3", "16")
    page, panel = show("/display")
    resize(page, panel, "se", (-300, -200))
    page.goto(server.url + "/expanded")
    assert_box(page.locator("#expanded-content"), width=1152, height=720)


def test_layout_survives_clear(show, server):
    server.save("John", "3", "16")
    page, panel = show("/display")
    resize(page, panel, "se", (-300, -200))
    box = panel.bounding_box()
    server.post("clear")
    expect(panel).to_be_hidden()
    server.save("John", "3", "17")
    expect(panel).to_be_visible()
    assert panel.bounding_box() == box


def test_text_shrinks_to_fit_and_grows_back(show, server):
    size = "element => parseFloat(getComputedStyle(element).fontSize)"
    server.save("John", "3", "16")
    page, panel = show("/expanded")
    text = panel.locator("[data-fit-text]").first
    normal = text.evaluate(size)
    resize(page, panel, "se", (-700, -400))
    page.wait_for_function("size => parseFloat(document.querySelector('[data-fit-text]').style.fontSize) < size", arg=normal)
    expect_text_to_fit(page, panel)
    resize(page, panel, "se", (700, 400))
    page.wait_for_function("size => parseFloat(document.querySelector('[data-fit-text]').style.fontSize) === size", arg=normal)


def test_the_longest_verse_fits(show, server):
    page, panel = show("/expanded")
    server.save("Esther", "8", "9")
    expect(panel).to_contain_text("Esther")
    expect_text_to_fit(page, panel)
