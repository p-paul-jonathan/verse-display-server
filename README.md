# ✝️ Verse Display Server

Choose a Bible verse on your phone or laptop and show it in English and Hindi on a projector, TV, or any other screen on the same network.

Verse Display Server runs on one computer. Every open page stays in sync: save a reference, clear it, or move to the next verse, and all the screens change immediately, without reloading.

![Control page with history, verse selection, and expanded view controls](./screenshots/control-light.png)

![Expanded view showing John 3:16 in Hindi and English](./screenshots/expanded-verse.png)

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [Open the app](#open-the-app)
- [Using the control page](#using-the-control-page)
- [Presentation pages](#presentation-pages)
- [Presenting a PDF](#presenting-a-pdf)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [How live updates work](#how-live-updates-work)
- [Development](#development)
- [Network and remote access](#network-and-remote-access)

## Features

- **One file to start:** open one file on Windows, macOS, or Linux; it sets everything up on the first run.
- **Bilingual:** book names and verse text in English (NASB) and Hindi (HIRV).
- **Quick selection:** search for a book and chapter, then enter single verses, lists, or ranges.
- **History:** bring back any of the last five selections with one click.
- **Verse by verse:** step through a selection with Prev and Next, or jump straight to a verse.
- **PDF presentations:** open a PDF, step through its pages, and pick up where you left off.
- **Live sync:** every control page and screen updates in place, and reconnects by itself after a dropped connection.
- **Adjustable screens:** move and resize the verse panel in the browser; the text shrinks to fit.
- **Phone friendly:** the control page works on phones and desktops, in light and dark mode.
- **Works offline:** after the first run, no internet connection is needed.

## Quick start

Install [Python 3.10 or newer](https://www.python.org/downloads/) once. On Windows, tick **Add python.exe to PATH** in the installer. Then open the one file for your system, from the file explorer or a terminal:

| System | File |
| --- | --- |
| Windows | `init.exe` |
| macOS | `init.command` |
| Linux | `init.sh` (choose **Run as a program**), or `init.desktop` |

Keep the file inside the project folder. On Windows, `init.bat` does the same job if `init.exe` is blocked. The first run needs internet: it creates a Python virtual environment and installs the dependencies. Later runs skip that and work offline. Each run starts both the Flask app and its companion WebSocket server.

When the window says **Ready!**, open [http://localhost:5050](http://localhost:5050). The window also shows the address of the [Presentation Master](#presenting-a-pdf).

If the project was downloaded as a ZIP, the system may warn about the file the first time because it is not signed:

- **Windows:** choose **More info**, then **Run anyway**.
- **macOS:** open **System Settings > Privacy & Security** and choose **Open Anyway**.

On Linux, right-click `init.sh` and choose **Run as a program**. `init.desktop` starts the same script with a double-click on desktops that allow it, such as KDE Plasma, Cinnamon, and Xfce. If asked, choose to trust or allow launching it. GNOME's file manager opens desktop entries as text, so use `init.sh` there.

### Stop the server

Press `Ctrl+C` in the window that is running the server, or close the window.

> Do not start this project with `flask run`. Start it with one of the scripts above or `python app.py`; otherwise the WebSocket server will not start.

## Open the app

| Page | Address | Purpose |
| --- | --- | --- |
| Control page | [http://localhost:5050/](http://localhost:5050/) | Choose, clear, and step through verses. |
| Reference display | [http://localhost:5050/display](http://localhost:5050/display) | Shows the reference in large text. |
| Expanded view | [http://localhost:5050/expanded](http://localhost:5050/expanded) | Shows the current verse in Hindi and English. |
| Presentation Master | [http://localhost:5050/presentation](http://localhost:5050/presentation) | Choose a PDF and step through its pages. |
| Presentation Display | [http://localhost:5050/presentation/display](http://localhost:5050/presentation/display) | Shows the current PDF page. |

### Use other devices

To open the pages on a phone, projector computer, or TV on the same network, replace `localhost` with the IP address of the computer running the server. For example:

```text
http://192.168.1.18:5050/expanded
```

To find that address:

- **Windows:** run `ipconfig` and look for **IPv4 Address**.
- **macOS:** open **System Settings > Network**, choose your connection, and open **Details**.
- **Linux:** run `hostname -I`.

The other devices need to reach both ports: `5050` for the pages and `5051` for live updates. If your firewall asks, allow access on private networks.

## Using the control page

### Choose a verse

<img src="./screenshots/book-search.png" alt="Searching for a book by typing john" width="420">

1. Choose a book. Type part of its English or Hindi name to search.
2. Choose a chapter.
3. Enter one or more verses. The label shows how many the chapter has.
4. Select **Save**.

You can enter single verses, lists, and ranges:

```text
1
14,18,23-25
1-5, 9, 12-14
```

A number above the chapter's last verse is lowered to the last verse.

**View Verse** opens the reference display in a new tab, and **View Expanded Verse** opens the expanded view. **Presentation Master** opens the page for [presenting a PDF](#presenting-a-pdf).

### Step through verses

Use **Expanded View Controls** on the control page to choose which verse of your saved selection appears in the expanded view. To step through verses, include more than one verse when you save—for example, enter `14-18` to move through verses 14, 15, 16, 17, and 18. The controls only navigate verses in that selection; they do not automatically include the rest of the chapter.

- **Prev** and **Next** move one verse at a time. **Prev** is disabled at the first selected verse, and **Next** is disabled at the last. If your selection contains only one verse, both are disabled.
- **Choose a Specific Verse** jumps to a verse in your selection. Its list contains only the verses you saved.

### Reuse a recent selection

**History** lists the last five selections, newest first. Select one to fill in the form and save it again in one step.

### Clear the screens

**Clear** removes the current selection and blanks every presentation page. History is kept.

### Phone layout and dark mode

On narrower screens, History moves below the controls. The sun or moon button switches between light and dark mode, and each browser remembers its choice. Until you choose, the page follows the device's setting.

![Control page in dark mode](./screenshots/control-dark.png)

<p>
  <img src="./screenshots/phone-light.png" alt="Control page on a phone in light mode" width="280">
  <img src="./screenshots/phone-dark.png" alt="Control page on a phone in dark mode" width="280">
</p>

## Presentation pages

The reference display shows the whole selected reference:

![Reference display showing John 3:14-18](./screenshots/reference-display.png)

The expanded view shows the text of the current verse in both languages, as pictured at the top of this page.

### Move and resize the panel

Everything on a presentation page sits in one panel that you can fit to your screen. You need a mouse and keyboard on that device.

- **See the edges:** hold **Alt** (Windows and Linux) or **Option** (macOS). A green outline appears until you release the key.
- **Move:** hold **Alt/Option** and drag anywhere inside the panel.
- **Resize:** drag any edge or corner.

![Expanded view with the green panel outline showing](./screenshots/expanded-adjusting.png)

![Reference display with the green panel outline showing](./screenshots/display-adjusting.png)

If the text no longer fits, it shrinks until it does. Each browser remembers the panel's size and position, separately for the two pages.

## Presenting a PDF

![Presentation Master with history, a page preview, and page controls](./screenshots/presentation-master.png)

1. On the computer that runs the server, open the [Presentation Master](http://localhost:5050/presentation) and select **Choose PDF**.
2. Select **View Presentation** and move the new window to the projector or TV, or open its address on another device.
3. Use **Prev** and **Next** to change pages. The preview and every open display follow.

<img src="./screenshots/presentation-files.png" alt="Choosing a PDF from a folder" width="520">

![Presentation Display showing a PDF page](./screenshots/presentation-display.png)

**History** lists the last five PDFs, newest first. Select one to open it at the page it was last on. The PDFs are read from where they are stored, so keep them there; a file that has been moved or deleted must be chosen again.

**Clear Presentation** blanks every Presentation Display and keeps the history. **Clear History** empties the list and leaves the current PDF on screen.

The Presentation Display has the same movable, resizable panel as the verse pages. It fills the window until you resize it. The page inside always keeps its proportions and stays centred, whatever the shape of the panel.

![Presentation Display with the green panel outline showing](./screenshots/presentation-adjusting.png)

Other devices can change pages and open PDFs from the history, but only the computer that runs the server, using a `localhost` address, can look through its folders. The app has no sign-in, so this keeps your files private from others on the network.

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

On Windows, in Command Prompt:

```bat
set PORT=8080
set WEBSOCKET_PORT=8081
init.bat
```

Then open `http://localhost:8080`. The pages find the WebSocket port by themselves.

To keep more than five history entries, raise `HISTORY_LIMIT` in `config.py`. `PRESENTATION_HISTORY_LIMIT` does the same for PDFs.

## Troubleshooting

### A page opens but does not update live

1. Start the app with one of the `init` files or `python app.py`, not `flask run`.
2. Check that the server window shows `[websocket] Listening on ws://0.0.0.0:5051`.
3. Check that the device can reach port `5051` as well as `5050`. A firewall often blocks one of them.
4. Look for WebSocket errors in the browser's developer console.

### Another device cannot open the pages

Check that both devices are on the same network, and that the firewall on the server computer allows ports `5050` and `5051`. Some guest Wi-Fi networks stop devices from reaching each other.

### The port is already in use

The server may already be running in another window. Close it, or choose [different ports](#configuration).

### The expanded view is empty

Save a selection on the control page first.

### Reset the panel layout

Clear the site data for the app in that browser, or run these in its developer console and reload the page:

```javascript
localStorage.removeItem('expanded-verse-layout-v2');
localStorage.removeItem('verse-display-layout-v1');
localStorage.removeItem('presentation-display-layout-v1');
```

### Read the server log

The server window logs each request with a short ID, its form values, the result, and the time taken. It also logs WebSocket connections and updates, and full tracebacks for errors:

```text
[request:abc12345] Started POST /selection from 127.0.0.1 parameters={'form': {'book': ['John'], ...}}
[request:abc12345] Action 'save_selection' succeeded; selection={...}
[websocket] Broadcasting selection update to 3 client(s)
[request:abc12345] Completed 200 OK /selection in 8.4ms (12345 bytes)
```

## How live updates work

Flask serves the pages, and a [`websockets`](https://websockets.readthedocs.io/) server runs beside it on its own port.

1. Each open page connects to the WebSocket server.
2. An action on the control page saves the new selection to `tmp/verse_cache.json`.
3. The server sends a `selection_updated` event to every connected page.
4. Each page fetches the new content and swaps it in without reloading.

If the connection drops, for example when a phone sleeps or the server restarts, the page reconnects on its own and catches up. If you are part-way through filling in the form, a change from another device updates everything except what you have typed.

PDF presentations work the same way, with their own `presentation_updated` event and `tmp/presentation_data.json`, so verses and presentations never refresh each other's pages. The server draws each PDF page as a picture with [`pypdfium2`](https://pypdfium2.readthedocs.io/), and the display loads only the current page and the ones on either side.

The current selection, presentation, and history are stored in `tmp/`, so they survive a restart.

## Development

To run the app without a launcher, on macOS or Linux:

```bash
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python app.py
```

### Adding an action

The code is laid out like a small Rails app. Each change a page can make has its own address:

| Request | Action |
| --- | --- |
| `POST /selection` | Save a selection. |
| `POST /selection/clear` | Clear the selection. |
| `POST /selection/previous`, `POST /selection/next` | Step through the verses. |
| `POST /selection/verse` | Jump to a verse. |
| `POST /history/clear` | Clear the history. |
| `POST /presentation` | Open a PDF. |
| `POST /presentation/reopen` | Open a PDF from the history. |
| `POST /presentation/previous`, `POST /presentation/next` | Step through the pages. |
| `POST /presentation/clear` | Clear the current presentation. |
| `POST /presentation/history/clear` | Clear the PDF history. |

To add one, put the logic in a service, call it from a controller through `perform_change`, which also updates every open page, and list its address in `routes.py`.

### Running the tests

| System | Command |
| --- | --- |
| macOS, Linux | `./test_suite.sh` |
| Windows | `test_suite.bat`, or `.\test_suite.ps1` in PowerShell |

The first run needs internet: it sets up a separate `venv-test` folder and downloads a test browser. The tests keep their data in temporary folders and use free ports, so they do not touch your saved verses or a running server.

They cover the Bible data, saving and stepping through verses, history, live updates, the start scripts for your system, PDF presentations, and every page in a real browser.

Anything you add is passed to [pytest](https://docs.pytest.org/):

```bash
./test_suite.sh -m "not browser"
./test_suite.sh tests/test_control_page.py --headed -n 0
```

If the browser cannot start on Linux because system libraries are missing, install them once:

```bash
sudo venv-test/bin/python -m playwright install-deps chromium
```

GitHub also runs the tests on Linux, macOS, and Windows for every pull request.

### Changing the styles

The pages use a prebuilt stylesheet, so running the app does not need Node.js. After changing any Tailwind classes in `templates/` or `static/`, or editing `styles/app.css` or `tailwind.config.js`, rebuild it with Node.js installed and commit the result:

```bash
npx tailwindcss@3.4.17 -i styles/app.css -o static/app.css --minify
```

The control page has a neumorphic look: surfaces and text appear raised from, or pressed into, a single background colour. It is built from a few classes defined in `tailwind.config.js`, where the colours and shadows of both themes are listed together:

| Class | Use |
| --- | --- |
| `neu-flat` | Panels, messages, and open dropdown menus. |
| `neu-convex` | Buttons and history tiles. |
| `neu-concave` | A button while it is held down. |
| `neu-pressed` | Text fields, the current verse, disabled buttons, and the chosen dropdown option. |
| `neu-depth-*` | How far a surface stands out or sinks in. Without one, it uses the depth of the surface around it. |
| `neu-text-embossed` | Raised text. Set once on the page, it covers everything inside. |
| `neu-focus` | The ring around the focused control. |

The class lists for shared parts, such as buttons and fields, are in `templates/partials/ui.html`. The presentation pages do not use any of these classes.

### Rebuilding init.exe

`init.exe` only runs the `init.bat` beside it, so changes to `init.bat` need no rebuild. If `launcher/init.c` changes, rebuild it on any system with [Zig](https://pypi.org/project/ziglang/):

```bash
pip install ziglang
python -m ziglang cc -target x86_64-windows-gnu -Os -s -o init.exe launcher/init.c
```

### Project structure

| Path | Purpose |
| --- | --- |
| `app.py` | Creates the app and starts both servers. |
| `routes.py` | Every address and the controller action that answers it. |
| `controllers/` | Read the request, call a service, and render the response. |
| `services/` | Verse lookup, the current selection, history, PDF presentations, state files, and live updates. |
| `config.py` | Settings and file locations. |
| `request_logging.py` | Logs each request. |
| `templates/index.html` | Control interface for saving and navigating selections. |
| `templates/display.html` | Reference-only presentation view and panel controls. |
| `templates/expanded.html` | Bilingual verse presentation view and panel controls. |
| `templates/presentation_master.html` | Control interface for PDF presentations. |
| `templates/presentation_display.html` | PDF page view and panel controls. |
| `templates/partials/` | The parts of each page that update in place. |
| `static/live.js` | Live-update connection shared by every page. |
| `static/presentation.js` | Panel moving, resizing, and text fitting for the verse and PDF displays. |
| `static/app.css` | Built stylesheet. Do not edit it by hand. |
| `static/fonts/` | The [Inter](https://rsms.me/inter/) font and its licence. |
| `styles/app.css`, `tailwind.config.js` | Stylesheet source and Tailwind settings. |
| `books.json` | English and Hindi Bible-book names. |
| `bibles/NASB.sqlite` | English NASB Bible database. |
| `bibles/HIRV.sqlite` | Hindi HIRV Bible database. |
| `init.exe`, `init.bat`, `init.ps1`, `init.command`, `init.sh`, `init.desktop` | One-file launchers for Windows, macOS, and Linux. |
| `launcher/init.c` | Source for `init.exe`. |
| `requirements.txt` | Python dependencies. |
| `tests/`, `pytest.ini`, `requirements-test.txt` | Tests, their settings, and their dependencies. |
| `test_suite.sh`, `test_suite.bat`, `test_suite.ps1` | Run the tests on each system. |
| `.github/workflows/tests.yml` | Runs the tests on every pull request. |
| `tmp/verse_cache.json`, `tmp/history.json` | Current selection and history, created at runtime. |
| `tmp/presentation_data.json` | Current presentation and PDF history, created at runtime. |
| `screenshots/` | Images used in this README. |

## Network and remote access

This project is designed primarily for trusted local networks. It has no authentication or access control, so do not expose it directly to the public internet.

For access outside your local network, use a trusted reverse proxy, VPN, or tunnel that forwards both the HTTP port and the WebSocket port. When serving the app over HTTPS, the WebSocket connection must also be proxied as secure WebSocket (`wss`) traffic; browsers will not allow a secure page to connect to an insecure `ws` endpoint.
