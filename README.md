# Remote Control

Control your Mac from your phone's browser, from anywhere, using very little mobile data.

- **Works from anywhere.** The phone and the Mac talk over [Tailscale](https://tailscale.com), a private, encrypted network between your own devices. Nothing is hosted on a website, no router ports are opened, and the phone doesn't need to be on the same Wi-Fi.
- **Uses little data.** The screen is sent as a small JPEG (about 15 KB on Low quality) and only when something changed. If nothing changed, nothing is sent.
- **Always on.** macOS starts the server at login, restarts it if it crashes, and keeps the Mac from idle-sleeping while it runs.
- **No dependencies.** Only Python 3 and macOS's built-in tools. No packages to install.

---

## Contents

- [Requirements](#requirements)
- [Setup](#setup)
- [Using it on your phone](#using-it-on-your-phone)
- [Gestures](#gestures)
- [Buttons and panels](#buttons-and-panels)
- [Settings](#settings)
- [Scripts and files](#scripts-and-files)
- [Managing the server](#managing-the-server)
- [Configuration](#configuration)
- [Test mode](#test-mode)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [How it works](#how-it-works)

---

## Requirements

- A Mac running macOS 13 or later (tested on macOS 26 Tahoe, Apple silicon)
- Python 3 (`python3`). Get it from [python.org](https://www.python.org/downloads/) if `python3 --version` fails.
- [Homebrew](https://brew.sh) (optional, used by `setup.sh` to install Tailscale)
- A free [Tailscale](https://tailscale.com) account
- A phone (iPhone or Android) with the Tailscale app and a web browser

---

## Setup

### 1. Get the code

```bash
git clone https://github.com/raja611/Remote-Control.git
cd Remote-Control
```

### 2. Run the setup script

```bash
bash setup.sh
```

This:
1. Installs the Tailscale app with Homebrew, if it isn't installed already. This asks for your Mac password.
2. Creates `~/Library/LaunchAgents/com.local.remotecontrol.plist` so the server starts at login and restarts if it stops.
3. Starts the server and prints your phone link.

### 3. Sign in to Tailscale

1. Open the **Tailscale** app on the Mac (menu bar icon) and sign in.
2. Install **Tailscale** on your phone ([iOS](https://apps.apple.com/app/tailscale/id1470499037), [Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn)) and sign in with the **same account**.
3. Turn Tailscale on on the phone.

The server only listens on the Mac's Tailscale address (100.x.x.x). If Tailscale isn't connected when the server starts, it waits up to 2 minutes, then exits and launchd retries.

### 4. Give Python permission to see and control the screen

macOS blocks screen capture and input control until you allow it.

1. Open **System Settings → Privacy & Security → Screen Recording**.
2. Click **+**, press **⌘⇧G** and paste the path of your Python app. For the python.org installer it is:
   ```
   /Library/Frameworks/Python.framework/Versions/3.14/Resources/Python.app
   ```
   (Change `3.14` to your version. Run `python3 -c "import sys; print(sys.base_prefix)"` and add `/Resources/Python.app`.)
3. Switch it on.
4. Do the same under **Accessibility**.
5. Restart the server so the new permissions apply:
   ```bash
   launchctl kickstart -k gui/$(id -u)/com.local.remotecontrol
   ```

### 5. Open it on your phone

Get your link:

```bash
grep "Open on phone" server.log | tail -n 1
```

It looks like `http://100.x.x.x:8765/?t=XXXXXXXX`. Open it in your phone's browser while Tailscale is on, and bookmark it.

Tip: use **Share → Add to Home Screen** (iPhone) or **⋮ → Add to Home screen** (Android) to get a full-screen app icon.

### 6. Keep the Mac reachable

- The server prevents idle sleep while it runs.
- Closing the lid still puts the Mac to sleep, unless it is plugged in with an external display connected.
- For extra safety, in **System Settings → Battery → Options**, turn on "Prevent automatic sleeping on power adapter when the display is off".

---

## Using it on your phone

By default you see only the Mac's screen and a slim top bar, and you control it by touch. Everything else appears when you tap a button.

Top bar, left to right:

| Item | What it does |
|---|---|
| ● dot + text | Green = connected, red = reconnecting. Also shows data used this session. |
| **Touch / Trackpad** | Switches between the two control modes (below). |
| **▤** | Shows or hides the key rows (⌘ ⌃ ⌥ ⇧, esc, tab, delete, return, arrows, •••). |
| **✦** | Opens the Mac controls panel. |
| **⌨︎** | Opens your phone's keyboard. What you type goes to the Mac as you type. |
| **⚙︎** | Settings. |

### Two control modes

- **Touch:** the phone screen is the Mac screen. Tap exactly where you want to click.
- **Trackpad:** the phone works like a MacBook trackpad and you move a cursor (shown as a ring).

### Typing

- Tap **⌨︎**. A row with ⌘ ⌃ ⌥ ⇧ esc tab ⌫ ⏎ appears above the keyboard.
- Letters, emoji, accents, backspace and Enter all go through as you type.
- Tap a modifier (⌘ ⌃ ⌥ ⇧) and it applies to the **next** key only. Double-tap it to keep it on; tap again to release.
- With ⌘ on, typing a letter sends a shortcut. For example, ⌘ then `c` sends Copy.
- While the keyboard is open, the page shrinks the Mac screen so all of it stays visible above the keyboard.

---

## Gestures

### Touch mode

| Gesture | Action |
|---|---|
| Tap | Click there |
| Tap twice / three times | Double-click / triple-click |
| Hold | Right-click |
| Hold, then move | Drag (e.g. move a window or select text) |
| Swipe | Scroll (keeps gliding after you lift) |
| Pinch | Zoom your phone's view of the screen (swipe moves around while zoomed) |
| Two-finger tap | Right-click |

### Trackpad mode (like a Mac trackpad)

| Gesture | Action |
|---|---|
| Slide one finger | Move the pointer. Slow = precise, fast = further. |
| Tap | Click |
| Tap twice / three times | Double-click / triple-click |
| Tap, then touch and move | Drag |
| Hold, then move | Drag |
| Hold and release | Right-click |
| Two fingers slide | Scroll, with momentum |
| Two-finger tap | Right-click |
| Pinch | Zoom in or out of the app (⌘+ / ⌘−) |
| Quick two-finger sideways swipe | Back / Forward |
| Two fingers in from the right edge | Notification Center |

### Multi-finger gestures (both modes)

| Fingers | Tap | Swipe up | Swipe down | Swipe left / right | Pinch in / spread out |
|---|---|---|---|---|---|
| 3 | Look up | Mission Control | App windows | Switch Space | — |
| 4 | Spotlight | Mission Control | App windows | Switch app | Apps / Show desktop |
| 5 | Screenshot tool | same as 4 | same as 4 | same as 4 | same as 4 |

A label appears on screen naming the gesture it recognised.

---

## Buttons and panels

### ▤ Key rows

- Row 1: ⌘ ⌃ ⌥ ⇧, esc, tab, delete, return
- Row 2: arrow keys and **•••**
- **•••** adds: Copy, Paste, Undo, Select all, App switcher, Spotlight, Mission Control, Close, Quit, New tab, Address bar, Reload, Page Up/Down, Home, End

### ✦ Mac controls

| Section | Buttons |
|---|---|
| Media & sound | Previous, Play/Pause, Next, Mute, Volume −/+ |
| Brightness | Screen −/+, Keyboard light −/+ |
| Windows & Spaces | Mission Control, App windows, Show desktop, Apps, ◀ Space, Space ▶, Next/Prev app, Next window, Minimize, Hide app, Full screen, Close, Quit app |
| System | Spotlight, Emoji, Screenshot, Settings, Force quit, Screen off, Lock, Notifications, Look up |
| Editing | Copy, Cut, Paste, Undo, Redo, Select all, Find, Save, New, ⌦ Delete, Home, End, Page ↑/↓, Line start/end, Word ◀/▶ |
| Browser | New tab, Address bar, Reload, Back, Forward, Reopen tab, Next/Prev tab, Zoom + |
| Function keys | F1–F12 |
| Clipboard | **To Mac** (put text on the Mac clipboard), **Get from Mac** (show the Mac clipboard on the phone), **Type it** |
| Open | Type an app name (`Safari`, `Notes`) or a web address (`https://…`) to open it on the Mac |
| Gestures | A reminder list of all gestures |

---

## Settings

Tap **⚙︎**:

| Setting | Options | Notes |
|---|---|---|
| Image quality | Low / Medium / High | Low ≈ 15 KB per screen update, Medium ≈ 35 KB, High uses more. |
| Refresh when idle | 1s / 2.5s / 6s / Paused | Right after you touch something it refreshes quickly anyway. |
| Trackpad speed | Slow / Normal / Fast | Pointer speed in Trackpad mode. |
| Send a block of text | text box | Types multi-line text on the Mac. |
| Refresh now | button | Forces a new screenshot. |

Settings are saved in the phone's browser.

---

## Scripts and files

| File | Purpose |
|---|---|
| `server.py` | The server. Captures the screen, serves the page, and turns phone input into real mouse, keyboard, scroll and media-key events. Python standard library only. |
| `index.html` | The phone app: screen view, gestures, keyboard, panels and settings. Served by `server.py`. |
| `setup.sh` | One-time setup: installs Tailscale, registers the server with launchd, starts it and prints your link. Safe to run again. |
| `uninstall.sh` | Stops the server and removes it from startup. Leaves the folder and Tailscale alone. |
| `.gitignore` | Keeps the token, logs and caches out of Git. |
| `.token` | *(created on first run, not in Git)* Your secret access token. |
| `server.log` | *(created at runtime, not in Git)* Server output, including your phone link. |

---

## Managing the server

| Task | Command |
|---|---|
| Show your phone link | `grep "Open on phone" server.log \| tail -n 1` |
| Restart | `launchctl kickstart -k gui/$(id -u)/com.local.remotecontrol` |
| Stop until next login | `launchctl unload ~/Library/LaunchAgents/com.local.remotecontrol.plist` |
| Start again | `launchctl load ~/Library/LaunchAgents/com.local.remotecontrol.plist` |
| Remove completely | `bash uninstall.sh` |
| Watch the log | `tail -f server.log` |
| Run by hand (for debugging) | `bash uninstall.sh && python3 server.py` |
| Check it's up (on the Mac) | `curl "http://$(/Applications/Tailscale.app/Contents/MacOS/Tailscale ip -4):8765/ping?t=$(cat .token)"` |

After editing `server.py`, restart it. After editing `index.html`, just reload the page on the phone.

---

## Configuration

Environment variables read by `server.py`. To use them with launchd, add an `EnvironmentVariables` dictionary to the plist, then restart.

| Variable | Default | Meaning |
|---|---|---|
| `RC_PORT` | `8765` | Port to listen on |
| `RC_HOST` | Tailscale IP | Address to listen on. Leave unset so it only listens on Tailscale. |
| `RC_DRYRUN` | off | `1` = test mode: log input instead of performing it |
| `RC_TESTIMG` | none | Serve this JPEG instead of the real screen (test mode) |

---

## Test mode

Try the phone page safely, without it clicking or typing on your Mac:

```bash
screencapture -x -t jpg /tmp/test.jpg
RC_HOST=127.0.0.1 RC_PORT=8766 RC_DRYRUN=1 RC_TESTIMG=/tmp/test.jpg python3 server.py
```

Open the printed link in a desktop browser (use the browser's phone emulation for touch). Every action is printed as `ACTION {...}` instead of being performed.

---

## Security

- The server listens **only** on the Mac's Tailscale address, so only devices signed in to your Tailscale account can reach it. It is never exposed to the public internet or your local Wi-Fi.
- Every request needs the token from `.token`. The token is the `t=` part of your link; treat the link like a password.
- To change the token: `rm .token`, restart the server, and use the new link from `server.log`.
- Traffic between devices is encrypted by Tailscale (WireGuard).
- `.token` and `server.log` are in `.gitignore`. Never commit them.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Page won't load | Check Tailscale is on and connected on **both** the phone and the Mac. Check the Mac is awake. Run the "Check it's up" command above. |
| "Wrong token" | Use the latest link from `server.log`. |
| Black screen / "capture failed" | Give Python **Screen Recording** permission (Setup step 4), then restart the server. |
| Taps or typing do nothing | Give Python **Accessibility** permission, then restart the server. |
| Log shows `nodename nor servname provided` | Old versions only. Update `server.py`. |
| Stuck on "Reconnecting…" | Usually the Mac slept or Tailscale disconnected. It reconnects by itself; the page retries automatically. |
| Uses too much data | Set quality to Low and refresh to 6s or Paused in ⚙︎. |
| Volume/brightness keys do nothing | Some Macs or external displays ignore synthetic brightness keys. Volume and media keys should work. |
| Python version changed | Run `bash setup.sh` again and re-add the new Python.app in Privacy settings. |

---

## How it works

```
Phone browser  ──(Tailscale, encrypted)──>  server.py on the Mac
   index.html                                 ├─ GET /frame   screenshot (JPEG), 204 if unchanged
   gestures → JSON actions  ──POST /action──> ├─ CoreGraphics mouse / keyboard / scroll events
                                              ├─ AppKit media keys (volume, brightness, play)
                                              └─ GET /clip, /cursor, /ping
```

- **Screen:** `screencapture` grabs the screen, `sips` shrinks and compresses it. The phone sends the last image's hash; if the screen hasn't changed the server replies with no image.
- **Input:** clicks, drags, keys and scrolling are posted directly as CoreGraphics events through Python `ctypes`. Scrolling uses trackpad phases and momentum so apps treat it like real trackpad scrolling.
- **Reliability:** each request has a timeout and retries, the page backs off while offline and reconnects when the phone comes back, idle connections are dropped, and the server restarts itself if the Tailscale address changes.

---

## License

MIT, see [LICENSE](LICENSE).
