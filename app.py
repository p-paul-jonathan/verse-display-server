from flask import Flask, render_template, request
import json
import os
import sqlite3

app = Flask(__name__)

BOOKS_PATH = os.path.join(app.root_path, "books.json")
CACHE_PATH = os.path.join(app.root_path, "tmp", "verse_cache.json")

BIBLES_DIR = os.path.join(app.root_path, "bibles")

BIBLE_DATABASES = {
    "en": os.path.join(BIBLES_DIR, "NASB.sqlite"),
    "hi": os.path.join(BIBLES_DIR, "HIRV.sqlite"),
}

os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)


# ---------- Helpers ----------

def load_books():
    """Load 66 Bible books from JSON."""
    with open(BOOKS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_selection(selection):
    """Save current verse selection to cache."""
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(selection, f, ensure_ascii=False, indent=2)


def load_selection():
    """Load current verse selection from cache file."""
    if not os.path.exists(CACHE_PATH):
        return {}

    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return {}
            return json.loads(content)
    except (json.JSONDecodeError, OSError):
        return {}


def clear_selection():
    """Delete the cache file if it exists."""
    if os.path.exists(CACHE_PATH):
        os.remove(CACHE_PATH)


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

def submit_selection(books):
    """Create and save a new verse selection."""
    selected_book_en = request.form.get("book")
    selected_book_hi = next(
        (b["hindi"] for b in books if b["english"] == selected_book_en),
        None
    )
    selected_chapter = request.form.get("chapter")
    selected_verses = request.form.get("verses")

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

    try:
        selected_index = next(
            index
            for index, verse in enumerate(selection["verse_array"])
            if str(verse) == selected_verse
        )
    except StopIteration:
        raise ValueError(f"Verse {selected_verse} is not in the current selection.")

    selection["verse_array_index"] = selected_index

    save_selection(selection)

    return selection


# ---------- Routes ----------

@app.route("/", methods=["GET", "POST"])
def index():
    books = load_books()
    selection = load_selection()
    message = None

    if request.method == "POST":
        action = request.form.get("action")

        actions = {
            "submit": lambda: submit_selection(books),
            "clear": lambda: (clear_selection() or None, "🧹 Cleared current selection."),
            "prev_verse": lambda: (previous_verse(selection), None),
            "next_verse": lambda: (next_verse(selection), None),
            "select_verse": lambda: (select_verse(selection), None)
        }

        if action in actions:
            try:
                selection, message = actions[action]()
            except ValueError as e:
                message = f"⚠️ {str(e)}"

    return render_template(
        "index.html",
        books=books,
        selection=selection,
        message=message
    )


@app.route("/display")
def display():
    selection = load_selection()
    return render_template("display.html", selection=selection)

@app.route("/expanded")
def expanded():
    selection = load_selection()

    expanded_verse = (
        get_expanded_verse(selection)
        if selection and selection.get("verse_array")
        else None
    )

    return render_template(
        "expanded.html",
        selection=selection,
        expanded_verse=expanded_verse
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050)
