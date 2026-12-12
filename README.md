# ✝️ Verse Display Server

A small Flask app for selecting Bible references and displaying them in English and Hindi. The current selection is saved locally, and WebSockets push changes to every open interface immediately.

## Current status

The app runs locally on HTTP port `5050` and WebSocket port `5051`, and provides three views:

- `/` — choose a book, chapter, and one or more verses; save or clear the selection; and move through selected verses with the expanded view controls.
- `/display` — show the selected reference in a large, black-background display.
- `/expanded` — show the current selected verse in Hindi and English with its reference.

Book names are available in English and Hindi. Verse input accepts individual numbers and ranges, such as `14,18,23-25`. The expanded controls step through the saved verses, stopping at the first and last verse rather than wrapping. Selections are stored in `tmp/verse_cache.json`.

The repository includes SQLite Bible databases for NASB (English) and HIRV (Hindi), along with the book name mapping in `books.json`.

## Screenshots

### Selection and expanded view controls

![Selection form and expanded view controls](./screenshots/current-controls.png)

### Expanded verse in Hindi and English

![Expanded bilingual verse display](./screenshots/expanded-verse.png)

### Reference display

![Large reference display](./screenshots/reference-display.png)

## Run locally

Run the initialization script to create the Python environment, install dependencies, and start the server:

```bash
./init.sh
```

Open [http://localhost:5050](http://localhost:5050). The server binds to `0.0.0.0`, so other devices on the same local network can open it using the host computer's local IP address and port `5050`. Ensure that port `5051` is also reachable: browsers use it for live updates.

To run it again later, use `./init.sh`; it reuses the existing environment.

### Diagnostic logs

The terminal prints detailed logs for every request, including its ID, method, parameters, status, response size, duration, and any traceback. It also logs WebSocket connections, disconnections, and broadcasts. Reproduce the issue, then copy the terminal output beginning with `[request:` or `[websocket]`.

## Project files

- `app.py` — Flask routes, selection cache, verse lookup, and previous/next controls.
- `templates/` — selection page and the two display pages.
- `books.json` — English and Hindi names for the Bible books.
- `bibles/` — English NASB and Hindi HIRV SQLite databases.
- `tmp/verse_cache.json` — saved current selection, created when a selection is saved.

## Optional tunnel

For remote access, the app can be exposed with [localtunnel](https://github.com/localtunnel/localtunnel):

```bash
lt -p 5050 -s <tunnel-subdomain>
```

For remote use, the WebSocket port must be exposed as well. If your tunnel provider only forwards one HTTP port, configure its reverse proxy to forward WebSocket traffic to port `5051`, or run the app behind a proxy that terminates both connections.
