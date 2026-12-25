import re
from flask import Flask, g, jsonify, render_template, request
from contextlib import closing
from functools import lru_cache
import asyncio
import json
import logging
import os
import socket
import sqlite3
import threading
import time
import uuid

from websockets.asyncio.server import serve

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

HISTORY_LIMIT = 5

BOOKS_PATH = os.path.join(app.root_path, "books.json")
CACHE_PATH = os.path.join(app.root_path, "tmp", "verse_cache.json")
HISTORY_PATH = os.path.join(app.root_path, "tmp", "history.json")

BIBLES_DIR = os.path.join(app.root_path, "bibles")
WEBSOCKET_HOST = os.environ.get("WEBSOCKET_HOST", "0.0.0.0")
WEBSOCKET_PORT = int(os.environ.get("WEBSOCKET_PORT", "5051"))
APP_PORT = int(os.environ.get("PORT", "5050"))

BIBLE_DATABASES = {
    "en": os.path.join(BIBLES_DIR, "NASB.sqlite"),
    "hi": os.path.join(BIBLES_DIR, "HIRV.sqlite"),
}

os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)

websocket_loop = None
websocket_clients = set()


# ---------- Request logging ----------

def request_parameters():
    """Return the incoming parameters in a safe, readable log format."""
    parameters = request.args.to_dict(flat=False)
    if request.form:
        parameters["form"] = request.form.to_dict(flat=False)
    if request.is_json:
        parameters["json"] = request.get_json(silent=True)
    return parameters or "{}"


@app.before_request
def log_request_started():
    """Log each incoming request with a short correlation ID."""
    g.request_id = uuid.uuid4().hex[:8]
    g.request_started_at = time.perf_counter()
    app.logger.info(
        "[request:%s] Started %s %s from %s parameters=%s",
        g.request_id,
        request.method,
        request.full_path.rstrip("?") or "/",
        request.remote_addr,
        request_parameters(),
    )


@app.after_request
def log_request_completed(response):
    """Log every response status, size, and elapsed duration."""
    elapsed_ms = (time.perf_counter() - g.request_started_at) * 1000
    app.logger.info(
        "[request:%s] Completed %s %s in %.1fms (%s bytes)",
        g.request_id,
        response.status,
        request.path,
        elapsed_ms,
        response.calculate_content_length() or 0,
    )
    return response


@app.teardown_request
def log_request_exception(exception):
    """Include a traceback whenever a request ends with an unhandled error."""
    if exception is not None:
        request_id = getattr(g, "request_id", "unknown")
        app.logger.error(
            "[request:%s] Failed %s %s",
            request_id,
            request.method,
            request.path,
            exc_info=(type(exception), exception, exception.__traceback__),
        )


# ---------- Helpers ----------

def load_from_json_file(file_path):
    if not os.path.exists(file_path):
        return {}

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return {}
            return json.loads(content)
    except (json.JSONDecodeError, OSError):
        return {}

def dump_to_json_file(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@lru_cache(maxsize=1)
def verse_limits():
    """Cache each book's verse maxima in chapter order."""
    limits = {}
    with closing(sqlite3.connect(f"file:{BIBLE_DATABASES['en']}?mode=ro", uri=True)) as db:
        for book, maximum in db.execute("""
            SELECT b.name, MAX(v.verse)
            FROM book b JOIN verse v ON v.book_id = b.id
            GROUP BY b.name, v.chapter ORDER BY b.name, v.chapter
        """):
            limits.setdefault(book, []).append(maximum)
    return limits


def load_books():
    """Load 66 Bible books from JSON."""
    return load_from_json_file(BOOKS_PATH)


def save_selection(selection):
    """Save current verse selection to cache."""
    dump_to_json_file(CACHE_PATH, selection)


def load_selection():
    """Load current verse selection from cache file."""
    return load_from_json_file(CACHE_PATH)


def clear_selection():
    """Delete the cache file if it exists."""
    if os.path.exists(CACHE_PATH):
        os.remove(CACHE_PATH)


def save_history(history):
    """Save current verse selection to history."""
    dump_to_json_file(HISTORY_PATH, history)

def check_verse_selection_equality(verse_1, verse_2):
    return (
            verse_1["book_en"] == verse_2["book_en"] and
            verse_1["book_hi"] == verse_2["book_hi"] and
            verse_1["chapter"] == verse_2["chapter"] and
            verse_1["verses"] == verse_2["verses"]
        )

def check_history_index(verses, selection):
    return next((i for (i, verse) in enumerate(verses) if (check_verse_selection_equality(verse, selection))), -1)

def load_history():
    """Load history, history limit defined in HISTORY_LIMIT"""
    return load_from_json_file(HISTORY_PATH)

def format_history(history, selection):
    try:
        verses = history["verses"]
    except KeyError:
        verses = []

    selection_index = check_history_index(verses, selection)
    if selection_index == -1:
        verses.insert(0, selection)
    else:
        verses.insert(0, verses.pop(selection_index))

    if len(verses) > HISTORY_LIMIT:
        verses.pop()

    history['verses'] = verses

    return history


# ---------- WebSocket updates ----------

async def websocket_handler(websocket):
    """Keep a connected browser available for selection-change broadcasts."""
    websocket_clients.add(websocket)
    app.logger.info(
        "[websocket] Connected client=%s active_clients=%s",
        websocket.remote_address,
        len(websocket_clients),
    )
    try:
        await websocket.wait_closed()
    finally:
        websocket_clients.discard(websocket)
        app.logger.info(
            "[websocket] Disconnected client=%s active_clients=%s",
            websocket.remote_address,
            len(websocket_clients),
        )


async def broadcast_selection_update(source):
    """Tell every open interface to refresh; source is the page that made the change."""
    if not websocket_clients:
        app.logger.info("[websocket] No clients to notify")
        return

    message = json.dumps({"type": "selection_updated", "source": source})
    clients = tuple(websocket_clients)
    app.logger.info("[websocket] Broadcasting selection update to %s client(s)", len(clients))
    results = await asyncio.gather(
        *(client.send(message) for client in clients),
        return_exceptions=True,
    )
    for client, result in zip(clients, results):
        if isinstance(result, Exception):
            websocket_clients.discard(client)
            app.logger.warning("[websocket] Dropped client after send failure: %s", result)


def notify_selection_update(source=None):
    """Schedule a browser update from Flask's request thread."""
    if websocket_loop and websocket_loop.is_running():
        app.logger.info("[websocket] Scheduling selection update")
        asyncio.run_coroutine_threadsafe(broadcast_selection_update(source), websocket_loop)
    else:
        app.logger.warning("[websocket] Selection changed before the WebSocket server was ready")


def run_websocket_server():
    """Run the WebSocket server alongside Flask in its own event-loop thread."""
    global websocket_loop
    websocket_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(websocket_loop)

    async def start_server():
        async with serve(websocket_handler, WEBSOCKET_HOST, WEBSOCKET_PORT):
            app.logger.info(
                "[websocket] Listening on ws://%s:%s",
                WEBSOCKET_HOST,
                WEBSOCKET_PORT,
            )
            await asyncio.Future()

    websocket_loop.run_until_complete(start_server())


def calculate_verse_array(selected_verses):
    def expand_chunk(chunk):
        parts = chunk.strip().split("-")

        if len(parts) == 1:
            return [int(parts[0])]

        start, end = map(int, parts)

        if start > end:
            raise ValueError(f"Invalid verse range: {chunk}")

        return list(range(start, end + 1))

    return [
        verse
        for chunk in selected_verses.split(",")
        for verse in expand_chunk(chunk)
    ]


def get_verse_text(database, book_en, book_hi, chapter, verse):
    """Fetch a verse from a Bible SQLite database."""

    connection = sqlite3.connect(
        f"file:{database}?mode=ro",
        uri=True
    )

    try:
        result = connection.execute(
            """
            SELECT v.text
            FROM verse v
            JOIN book b ON b.id = v.book_id
            WHERE b.name IN (?, ?)
              AND v.chapter = ?
              AND v.verse = ?
            LIMIT 1
            """,
            (book_en, book_hi, chapter, verse)
        ).fetchone()

        return result[0] if result else None

    finally:
        connection.close()


def get_expanded_verse(selection):
    """Fetch the current verse in both English and Hindi."""

    verse = selection["verse_array"][selection["verse_array_index"]]

    english = get_verse_text(
        BIBLE_DATABASES["en"],
        selection["book_en"],
        selection["book_hi"],
        selection["chapter"],
        verse
    )

    hindi = get_verse_text(
        BIBLE_DATABASES["hi"],
        selection["book_en"],
        selection["book_hi"],
        selection["chapter"],
        verse
    )

    return {
        "english": english,
        "hindi": hindi,
        "reference": verse
    }

# ---------- Actions ----------

def submit_selection(books, history):
    """Create and save a new verse selection."""
    selected_book_en = request.form.get("book")
    selected_book_hi = next(
        (b["hindi"] for b in books if b["english"] == selected_book_en),
        None
    )
    selected_chapter = request.form.get("chapter")
    if not selected_book_hi:
        raise ValueError("Please choose a book.")
    limits = verse_limits()[selected_book_en]
    limit = len(limits)
    if selected_chapter not in map(str, range(1, limit + 1)):
        raise ValueError(f"Choose a chapter from 1 to {limit} for {selected_book_en}.")
    selected_verses = request.form.get("verses", "")
    if not selected_verses.strip():
        raise ValueError("Please enter a verse.")

    for chunk in selected_verses.split(","):
        if not re.fullmatch(r"\s*\d+\s*(-\s*\d+\s*)?", chunk):
            raise ValueError("Enter verses like 1, 2-5, 10.")

    # Cap both ends before expanding ranges, even for direct form submissions.
    maximum = limits[int(selected_chapter) - 1]

    def cap_verse(match):
        number = int(match.group())
        if number < 1:
            raise ValueError("Verse numbers start at 1.")
        return str(min(number, maximum))

    selected_verses = re.sub(r"\d+", cap_verse, selected_verses)
    verse_array = calculate_verse_array(selected_verses)

    selection = {
        "book_en": selected_book_en,
        "book_hi": selected_book_hi,
        "chapter": selected_chapter,
        "verses": selected_verses,
        "verse_array": verse_array,
        "verse_array_index": 0
    }

    save_selection(selection)
    save_history(
        format_history(
            history,
            selection
        )
    )

    return selection, (
        f"✅ Saved: {selected_book_en} | "
        f"{selected_book_hi} {selected_chapter}:{selected_verses}"
    )


def previous_verse(selection):
    """Move to the previous verse."""
    if not selection or not selection.get("verse_array"):
        return selection

    selection["verse_array_index"] = max(
        0,
        selection.get("verse_array_index", 0) - 1
    )

    save_selection(selection)
    return selection


def next_verse(selection):
    """Move to the next verse."""
    if not selection or not selection.get("verse_array"):
        return selection

    last_index = len(selection["verse_array"]) - 1

    selection["verse_array_index"] = min(
        last_index,
        selection.get("verse_array_index", 0) + 1
    )

    save_selection(selection)
    return selection

def select_verse(selection):
    """Jump directly to a selected verse."""

    if not selection or not selection.get("verse_array"):
        raise ValueError("No verse selection available.")

    selected_verse = request.form.get("verse", "").strip()

    if not selected_verse:
        raise ValueError("Please select a verse.")

    matches = [
        index
        for index, verse in enumerate(selection["verse_array"])
        if str(verse) == selected_verse
    ]
    if not matches:
        raise ValueError(f"Verse {selected_verse} is not in the current selection.")

    # A verse can be listed more than once, so prefer the place that was chosen.
    selected_index = request.form.get("verse_index", type=int)
    selection["verse_array_index"] = selected_index if selected_index in matches else matches[0]

    save_selection(selection)

    return selection


# ---------- Routes ----------

def wants_state():
    """True when an open page asks for its live content rather than a full page."""
    return request.headers.get("X-Requested-With") == "fetch"


@app.route("/", methods=["GET", "POST"])
def index():
    books = load_books()
    selection = load_selection()
    message = None
    error = False
    history = load_history()

    if request.method == "POST":
        action = request.form.get("action")
        app.logger.info("[request:%s] Processing action=%r", g.request_id, action)

        actions = {
            "submit": lambda: submit_selection(books, history),
            "clear": lambda: (clear_selection() or None, "🧹 Cleared current selection."),
            "prev_verse": lambda: (previous_verse(selection), None),
            "next_verse": lambda: (next_verse(selection), None),
            "select_verse": lambda: (select_verse(selection), None)
        }

        if action in actions:
            try:
                selection, message = actions[action]()
                app.logger.info(
                    "[request:%s] Action %r succeeded; selection=%s",
                    g.request_id,
                    action,
                    selection,
                )
                notify_selection_update(request.headers.get("X-Client-Id"))
            except ValueError as e:
                message = f"⚠️ {str(e)}"
                error = True
                app.logger.warning(
                    "[request:%s] Action %r rejected: %s",
                    g.request_id,
                    action,
                    e,
                )
        else:
            app.logger.warning("[request:%s] Unknown action=%r", g.request_id, action)

    if wants_state():
        live = {"selection": selection, "history": history}
        return jsonify(
            selection=selection or None,
            message=message,
            error=error,
            panels={
                "current": render_template("partials/current.html", **live),
                "expanded": render_template("partials/expanded_controls.html", **live),
                "history": render_template("partials/history.html", **live),
            },
        )

    return render_template(
        "index.html",
        books=books,
        verse_limits=verse_limits(),
        max_chapters=max(map(len, verse_limits().values())),
        selection=selection,
        message=message,
        error=error,
        websocket_port=WEBSOCKET_PORT,
        history=history,
    )


@app.route("/display")
def display():
    selection = load_selection()

    if wants_state():
        return jsonify(html=render_template("partials/display.html", selection=selection))

    return render_template(
        "display.html",
        selection=selection,
        websocket_port=WEBSOCKET_PORT,
    )

@app.route("/expanded")
def expanded():
    selection = load_selection()

    expanded_verse = (
        get_expanded_verse(selection)
        if selection and selection.get("verse_array")
        else None
    )

    if wants_state():
        return jsonify(html=render_template(
            "partials/expanded.html",
            selection=selection,
            expanded_verse=expanded_verse,
        ))

    return render_template(
        "expanded.html",
        selection=selection,
        expanded_verse=expanded_verse,
        websocket_port=WEBSOCKET_PORT,
    )


def run_http_server(host):
    """Run Flask on the given address."""
    # Python looks up the computer's full network name at startup. Nothing here
    # uses it, and the lookup can stall for a minute on some networks.
    socket.getfqdn = lambda name="": name
    app.run(host=host, port=APP_PORT, threaded=True, use_reloader=False)


if __name__ == "__main__":
    threading.Thread(target=run_websocket_server, daemon=True).start()
    run_http_server("0.0.0.0")
