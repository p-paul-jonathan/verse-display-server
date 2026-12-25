"""Run the app as app.py does, but keep its saved state in the folder given."""
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app  # noqa: E402

folder = Path(sys.argv[1])
app.CACHE_PATH = str(folder / "verse_cache.json")
app.HISTORY_PATH = str(folder / "history.json")
threading.Thread(target=app.run_websocket_server, daemon=True).start()
app.run_http_server("127.0.0.1")
