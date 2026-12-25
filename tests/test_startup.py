"""Starting the web server."""
import socket
import urllib.request
from threading import Thread

from werkzeug.serving import make_server


def test_startup_does_not_wait_for_a_name_lookup(app, monkeypatch):
    """Looking up this computer's name can stall for a minute on some networks."""
    lookups = []
    monkeypatch.setattr(socket, "gethostbyaddr", lambda name: lookups.append(name) or (name, [], []))
    monkeypatch.setattr(socket, "getfqdn", socket.getfqdn)  # Undo the app's change afterwards.

    def serve_one_request(host, **_):
        server = make_server(host, 0, app.app)
        thread = Thread(target=server.handle_request)
        thread.start()
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/", timeout=10) as response:
            assert response.status == 200
        thread.join()
        server.server_close()

    monkeypatch.setattr(app.app, "run", serve_one_request)
    app.run_http_server("0.0.0.0")
    assert lookups == []
