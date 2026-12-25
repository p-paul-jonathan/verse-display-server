"""The WebSocket messages that keep pages in sync."""
import json

import pytest
from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from helpers import wait_until


@pytest.fixture
def listen(server):
    """Connect as an open page would."""
    sockets = []

    def open_socket():
        before = server.log().count("[websocket] Connected")
        socket = connect(f"ws://127.0.0.1:{server.websocket_port}")
        sockets.append(socket)
        wait_until(lambda: server.log().count("[websocket] Connected") > before, server.log)
        return socket

    yield open_socket
    for socket in sockets:
        socket.close()


def receive(socket):
    return json.loads(socket.recv(timeout=5))


def assert_silent(socket):
    with pytest.raises(TimeoutError):
        socket.recv(timeout=0.4)


def test_every_page_hears_about_a_change(server, listen):
    pages = [listen() for _ in range(3)]
    server.save("John", "3", "16")
    for page in pages:
        assert receive(page) == {"type": "selection_updated", "source": None}


def test_the_message_names_the_page_that_made_the_change(server, listen):
    page = listen()
    server.post("clear", headers={"X-Client-Id": "abc123"})
    assert receive(page)["source"] == "abc123"


def test_every_action_is_announced(server, listen):
    page = listen()
    server.save("John", "3", "14-18")
    server.post("next_verse")
    server.post("prev_verse")
    server.post("select_verse", verse="17")
    server.post("clear")
    for _ in range(5):
        assert receive(page)["type"] == "selection_updated"
    assert_silent(page)


def test_rejected_and_unknown_actions_are_not_announced(server, listen):
    page = listen()
    assert server.post("submit", book="John", chapter="99", verses="1")["error"]
    server.post("explode")
    assert_silent(page)


def test_a_closed_page_does_not_stop_the_others(server, listen):
    closed, page = listen(), listen()
    closed.close()
    server.save("John", "3", "16")
    assert receive(page)["type"] == "selection_updated"
    with pytest.raises(ConnectionClosed):
        closed.recv(timeout=1)


def test_a_change_with_no_pages_open(own_server):
    own_server.save("John", "3", "16")
    wait_until(lambda: "No clients to notify" in own_server.log(), own_server.log)


def test_the_selection_survives_a_restart(own_server):
    own_server.save("John", "3", "14-18")
    own_server.post("next_verse")
    own_server.stop()
    own_server.start()
    state = own_server.post("unknown")
    assert state["selection"]["verse_array_index"] == 1
    assert "3:14-18" in state["panels"]["history"]
