import pytest

import app as app_module
from helpers import AS_STATE, LiveServer


# ---------- Server code, without a network ----------

@pytest.fixture
def app(tmp_path, monkeypatch):
    """The app module with its saved state in a temporary folder."""
    monkeypatch.setattr(app_module, "CACHE_PATH", str(tmp_path / "verse_cache.json"))
    monkeypatch.setattr(app_module, "HISTORY_PATH", str(tmp_path / "history.json"))
    return app_module


@pytest.fixture
def client(app):
    return app.app.test_client()


@pytest.fixture
def act(client):
    """Send a control page action and return the state the page receives."""
    def send(action, **fields):
        response = client.post("/", data={"action": action, **fields}, headers=AS_STATE)
        assert response.status_code == 200
        return response.json
    return send


@pytest.fixture
def save(act):
    def send(book="John", chapter="3", verses="14-18"):
        return act("submit", book=book, chapter=chapter, verses=verses)
    return send


# ---------- The whole app, running ----------

@pytest.fixture(scope="session")
def shared_server(tmp_path_factory):
    server = LiveServer(tmp_path_factory.mktemp("server"))
    try:
        server.start()
        yield server
    finally:
        server.stop()


@pytest.fixture
def server(shared_server):
    """A running app with nothing saved."""
    shared_server.reset()
    return shared_server


@pytest.fixture
def own_server(tmp_path):
    """A running app that a test may stop and start."""
    server = LiveServer(tmp_path)
    try:
        server.start()
        yield server
    finally:
        server.stop()


# ---------- Browser ----------

# Counts live connections, so tests can wait for one to open.
COUNT_CONNECTIONS = """
  window.liveConnections = 0;
  window.WebSocket = class extends WebSocket {
    constructor(...options) {
      super(...options);
      this.addEventListener('open', () => { window.liveConnections += 1; });
    }
  };
"""


@pytest.fixture
def new_page(new_context):
    """Open pages in separate browsers, and fail on any script error."""
    errors = []

    def open_page(url, **options):
        options = {"viewport": {"width": 1440, "height": 900}, "color_scheme": "light", **options}
        context = new_context(**options)
        # The web font is optional. Blocking it keeps the tests offline.
        context.route(lambda address: "//127.0.0.1:" not in address, lambda route: route.abort())
        context.add_init_script(COUNT_CONNECTIONS)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(f"{url}: {error}"))
        page.goto(url)
        page.wait_for_function("window.liveConnections > 0")
        return page

    yield open_page
    assert not errors, errors


@pytest.fixture
def control(new_page, server):
    """Open a control page."""
    return lambda **options: new_page(server.url, **options)
