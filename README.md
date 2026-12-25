# ✝️ Verse Display Server

Verse Display Server is a local web app for choosing Bible verses and presenting them in English and Hindi. It is designed for a control device and one or more projector, TV, or browser displays on the same network.

Every open browser stays in sync. Save a new reference, clear it, or change the active verse on the control page, and the home page, reference display, and expanded bilingual display update immediately through WebSockets.

## What it does

- Select a book, chapter, and one or more verses on the control page.
- Reload a recent selection with one click from the History panel.
- Display the selected reference in English and Hindi at `/display`.
- Display the current selected verse in Hindi and English at `/expanded`.
- Step backward, forward, or jump to any verse in a multi-verse selection.
- Keep all connected browsers synchronized in real time.
- Move and resize both presentation panels directly in the browser.
- Persist the current Bible selection locally between server restarts.
- Print detailed request and WebSocket diagnostics in the server terminal.

The included Bible data is NASB for English and HIRV for Hindi.

## Quick start

Install [Python 3.10 or newer](https://www.python.org/downloads/) once. On Windows, tick **Add python.exe to PATH** in the installer. Then open the one file for your system, from the file explorer or a terminal:

| System | File |
| --- | --- |
| Windows | `init.exe` (or `init.bat`) |
| macOS | `init.command` |
| Linux | `init.sh` |

Keep the file inside the project folder. The first run needs internet: it creates a Python virtual environment and installs the dependencies. Later runs skip that and work offline. Each run starts both the Flask app and its companion WebSocket server.

When the window says **Ready!**, open [http://localhost:5050](http://localhost:5050).

If the project was downloaded as a ZIP, the system may warn about the file the first time because it is not signed:

- **Windows:** choose **More info**, then **Run anyway**.
- **macOS:** open **System Settings > Privacy & Security** and choose **Open Anyway**.

### Stop the server

Press `Ctrl+C` in the window that is running the server, or close the window.

> Do not start this project with `flask run`. Start it with one of the scripts above or `python app.py`; otherwise the WebSocket server will not start.

## Open the app

The default HTTP app port is `5050`. The WebSocket port is `5051`.

| URL | Purpose |
| --- | --- |
| [http://localhost:5050/](http://localhost:5050/) | Control page: choose, clear, and navigate verses. |
| [http://localhost:5050/display](http://localhost:5050/display) | Large reference-only presentation view. |
| [http://localhost:5050/expanded](http://localhost:5050/expanded) | Bilingual current-verse presentation view. |

Open the presentation URLs in a second browser window, a projector computer, or any device on the same local network. The app binds to all local network interfaces, so another device can use your computer's LAN address instead of `localhost`, for example:

```text
http://192.168.1.18:5050/expanded
```

Both ports must be reachable from display devices:

- `5050` for the web pages
- `5051` for real-time updates

If a display page opens but does not update live, check that port `5051` is not blocked by a firewall or network rule.

## Using the control page

### Choose a reference

1. Pick or search for a Bible book.
2. Pick or search for a chapter.
3. Enter one or more verse numbers.
4. Select **Save**.

Verse input supports individual verses, comma-separated groups, and ranges. For example:

```text
1
14,18,23-25
1-5, 9, 12-14
```

The saved selection appears beneath the form. The **View Verse** and **View Expanded Verse** links open the presentation pages in a new tab.

### Navigate a multi-verse selection

When a selection contains more than one verse, the expanded controls appear on the control page.

- **Previous** moves to the prior selected verse.
- **Next** moves to the next selected verse.
- **Choose a specific verse** jumps directly to a verse in the saved selection.

Navigation stops at the first and last selected verse; it does not wrap around.

### Clear the selection

Select **Clear** to remove the current selection. Every connected presentation page clears immediately.

## Presentation controls

Both `/display` and `/expanded` use a movable, resizable presentation panel. The panel includes all of the content for that view, including the reference in the expanded view.

### Show adjustment mode

Hold **Alt** on Windows/Linux or **Option** on macOS.

While the key is held, the panel shows a bright green outline and glow. The outline disappears as soon as the key is released, keeping the presentation clean.

### Move the panel

Hold **Alt/Option**, then drag anywhere inside the panel. The panel stays within the browser viewport.

### Resize the panel

Drag any edge or any corner of the panel. It can be resized from all eight directions.

The panel size and position are saved in that browser's local storage, so they survive page reloads and live verse updates. `/display` and `/expanded` retain their own independent layouts.

### Automatic text sizing

Text uses its normal large display size whenever it fits. If the panel is made smaller, the text scales down proportionally until all of the verse and reference content fits inside the panel. It recalculates when you resize the panel, resize the browser window, or receive a live content update.

## Real-time updates

The app uses the Python [`websockets`](https://websockets.readthedocs.io/) library alongside Flask.

1. A browser opens `/`, `/display`, or `/expanded`.
2. The page connects to the shared WebSocket server on port `5051`.
3. A successful selection action saves the new state to `tmp/verse_cache.json`.
4. The server broadcasts a `selection_updated` event to every connected browser.
5. Each browser fetches the new selection and updates in place, without reloading the page.

If the connection drops, for example when a phone sleeps or the server restarts, the page reconnects on its own and catches up. If you are part-way through filling in the form, a change from another device updates everything except what you have typed.

This means multiple control pages can remain open at once. A verse change made from one browser is reflected in all the others as well as on the presentation screens.

## Configuration

The following environment variables are optional:

| Variable | Default | Purpose |
| --- | --- | --- |
| `PORT` | `5050` | HTTP port for Flask pages. |
| `WEBSOCKET_PORT` | `5051` | WebSocket port used for live updates. |
| `WEBSOCKET_HOST` | `0.0.0.0` | Address on which the WebSocket server listens. |

For example, on macOS/Linux:

```bash
PORT=8080 WEBSOCKET_PORT=8081 ./init.sh
```

Then open `http://localhost:8080`; browsers will connect to WebSocket port `8081` automatically.

## Terminal logs and troubleshooting

The server writes verbose, Rails-style diagnostics to the terminal. Logs include:

- A short request ID
- HTTP method, URL, client IP address, and submitted parameters
- Selection action and outcome
- Response status, response size, and duration
- Full tracebacks for unhandled request errors
- WebSocket startup, browser connections, disconnections, broadcasts, and send failures

Typical output looks like this:

```text
[request:abc12345] Started POST / from 127.0.0.1 parameters={'form': {'action': ['submit'], ...}}
[request:abc12345] Action 'submit' succeeded; selection={...}
[websocket] Broadcasting selection update to 3 client(s)
[request:abc12345] Completed 200 OK / in 8.4ms (12345 bytes)
```

### Page does not update live

1. Confirm you started the app with one of the `init` files or `python app.py`—not `flask run`.
2. Confirm the terminal prints `[websocket] Listening on ws://0.0.0.0:5051`.
3. Confirm every display device can reach port `5051` as well as port `5050`.
4. Open the browser developer console and look for WebSocket connection errors.

### A control action does not work

Check the terminal output for the request ID and any `[request:...]` warning or traceback. The submitted form parameters and the action outcome are logged together.

### The panel layout needs to be reset

Panel position and size are stored per browser in local storage. Clear the site data for the app in that browser, or remove the following keys through the browser console:

```javascript
localStorage.removeItem('expanded-verse-layout-v2');
localStorage.removeItem('verse-display-layout-v1');
```

Reload the relevant presentation page afterward.

### No verses appear in the expanded view

Save a selection from the control page first. The expanded view requires a current selection and a current verse within that selection.

## Changing the styles

The pages use a prebuilt stylesheet, so running the app does not need Node.js. After changing any Tailwind classes in `templates/` or `static/`, or editing `styles/app.css` or `tailwind.config.js`, rebuild it with Node.js installed and commit the result:

```bash
npx tailwindcss@3.4.17 -i styles/app.css -o static/app.css --minify
```

## Rebuilding init.exe

`init.exe` only runs the `init.bat` beside it, so changes to `init.bat` need no rebuild. If `launcher/init.c` changes, rebuild it on any system with [Zig](https://pypi.org/project/ziglang/):

```bash
pip install ziglang
python -m ziglang cc -target x86_64-windows-gnu -Os -s -o init.exe launcher/init.c
```

## Network and remote access notes

This project is designed primarily for trusted local networks. It has no authentication or access control, so do not expose it directly to the public internet.

For access outside your local network, use a trusted reverse proxy, VPN, or tunnel that forwards both the HTTP port and the WebSocket port. When serving the app over HTTPS, the WebSocket connection must also be proxied as secure WebSocket (`wss`) traffic; browsers will not allow a secure page to connect to an insecure `ws` endpoint.

## Project structure

| Path | Purpose |
| --- | --- |
| `app.py` | Flask routes, Bible lookup, selection cache, logging, and WebSocket broadcast service. |
| `templates/index.html` | Control interface for saving and navigating selections. |
| `templates/display.html` | Reference-only presentation view and panel controls. |
| `templates/expanded.html` | Bilingual verse presentation view and panel controls. |
| `templates/partials/` | The parts of each page that update in place. |
| `static/live.js` | Live-update connection shared by all three pages. |
| `static/presentation.js` | Panel moving, resizing, and text fitting for both presentation views. |
| `static/app.css` | Built stylesheet. Do not edit it by hand. |
| `styles/app.css`, `tailwind.config.js` | Stylesheet source and Tailwind settings. |
| `books.json` | English and Hindi Bible-book names. |
| `bibles/NASB.sqlite` | English NASB Bible database. |
| `bibles/HIRV.sqlite` | Hindi HIRV Bible database. |
| `init.exe`, `init.bat`, `init.command`, `init.sh` | One-file launchers for Windows, macOS, and Linux. |
| `launcher/init.c` | Source for `init.exe`. |
| `requirements.txt` | Python dependencies. |
| `tmp/verse_cache.json` | Current saved selection, created at runtime. |

## Screenshots

### Selection and expanded controls

![Selection form and expanded view controls](./screenshots/current-controls.png)

### Expanded bilingual verse

![Expanded bilingual verse display](./screenshots/expanded-verse.png)

### Reference display

![Large reference display](./screenshots/reference-display.png)

### Expanded view adjustment mode

Hold Alt/Option to reveal the movable and resizable panel outline around the bilingual verse display.

![Expanded view in adjustment mode](./screenshots/expanded-adjusting.png)

### Reference display adjustment mode

The reference display has the same adjustment controls.

![Reference display in adjustment mode](./screenshots/display-adjusting.png)
