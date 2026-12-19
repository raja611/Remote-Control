#!/usr/bin/env python3
"""Low-bandwidth remote control for macOS (stdlib only).

- Screen: small JPEG, sent only when it changed (204 + 0 bytes otherwise).
- Input: native CoreGraphics events via ctypes (fast, no helper processes).
- Network: binds only to this Mac's Tailscale address; token required.
"""
import ctypes, ctypes.util, hashlib, http.server, json, os, re, secrets
import subprocess, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(HERE, ".token")
PORT = int(os.environ.get("RC_PORT", "8765"))
DRYRUN = os.environ.get("RC_DRYRUN") == "1"  # test mode: log input instead of performing it

if not os.path.exists(TOKEN_FILE):
    with open(TOKEN_FILE, "w") as f:
        f.write(secrets.token_urlsafe(24))
    os.chmod(TOKEN_FILE, 0o600)
TOKEN = open(TOKEN_FILE).read().strip()

# ---------------------------------------------------------------- CoreGraphics
CG = ctypes.CDLL(ctypes.util.find_library("CoreGraphics"))
CF = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))


class Pt(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class Rect(ctypes.Structure):
    _fields_ = [("origin", Pt), ("w", ctypes.c_double), ("h", ctypes.c_double)]


vp = ctypes.c_void_p
CG.CGMainDisplayID.restype = ctypes.c_uint32
CG.CGDisplayBounds.restype = Rect
CG.CGDisplayBounds.argtypes = [ctypes.c_uint32]
CG.CGEventCreate.restype = vp
CG.CGEventCreate.argtypes = [vp]
CG.CGEventGetLocation.restype = Pt
CG.CGEventGetLocation.argtypes = [vp]
CG.CGEventCreateMouseEvent.restype = vp
CG.CGEventCreateMouseEvent.argtypes = [vp, ctypes.c_uint32, Pt, ctypes.c_uint32]
CG.CGEventCreateKeyboardEvent.restype = vp
CG.CGEventCreateKeyboardEvent.argtypes = [vp, ctypes.c_uint16, ctypes.c_bool]
CG.CGEventKeyboardSetUnicodeString.argtypes = [vp, ctypes.c_ulong, ctypes.POINTER(ctypes.c_uint16)]
CG.CGEventSetFlags.argtypes = [vp, ctypes.c_uint64]
CG.CGEventSetIntegerValueField.argtypes = [vp, ctypes.c_uint32, ctypes.c_int64]
CG.CGEventCreateScrollWheelEvent2.restype = vp
CG.CGEventCreateScrollWheelEvent2.argtypes = [vp, ctypes.c_uint32, ctypes.c_uint32,
                                              ctypes.c_int32, ctypes.c_int32, ctypes.c_int32]
CG.CGEventPost.argtypes = [ctypes.c_uint32, vp]
CF.CFRelease.argtypes = [vp]

HID = 0
MOD = {"shift": 0x20000, "ctrl": 0x40000, "alt": 0x80000, "cmd": 0x100000}
KEYS = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
    "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19,
    "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25, "7": 26, "-": 27, "8": 28,
    "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "l": 37, "j": 38,
    "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46, ".": 47,
    "`": 50, "return": 36, "tab": 48, "space": 49, "delete": 51, "esc": 53,
    "fwddelete": 117, "home": 115, "end": 119, "pageup": 116, "pagedown": 121,
    "left": 123, "right": 124, "down": 125, "up": 126,
    "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98,
    "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111,
}
MOUSE = {  # button -> (down, up, dragged)
    "left": (1, 2, 6),
    "right": (3, 4, 7),
}
_held = {"button": None}
_lock = threading.Lock()


def _post(ev):
    CG.CGEventPost(HID, ev)
    CF.CFRelease(ev)


def bounds():
    r = CG.CGDisplayBounds(CG.CGMainDisplayID())
    return r.origin.x, r.origin.y, r.w, r.h


def cursor():
    e = CG.CGEventCreate(None)
    p = CG.CGEventGetLocation(e)
    CF.CFRelease(e)
    return p.x, p.y


def rel_to_abs(rx, ry):
    ox, oy, w, h = bounds()
    return ox + max(0.0, min(1.0, rx)) * (w - 1), oy + max(0.0, min(1.0, ry)) * (h - 1)


def clamp(x, y):
    ox, oy, w, h = bounds()
    return max(ox, min(ox + w - 1, x)), max(oy, min(oy + h - 1, y))


def mouse_to(x, y):
    x, y = clamp(x, y)
    b = _held["button"]
    etype = MOUSE[b][2] if b else 5
    _post(CG.CGEventCreateMouseEvent(None, etype, Pt(x, y), 1 if b == "right" else 0))


def mouse_btn(button, down, x=None, y=None, count=1):
    if x is None:
        x, y = cursor()
    d, u, _ = MOUSE.get(button, MOUSE["left"])
    ev = CG.CGEventCreateMouseEvent(None, d if down else u, Pt(x, y), 1 if button == "right" else 0)
    CG.CGEventSetIntegerValueField(ev, 1, count)  # kCGMouseEventClickState
    _post(ev)
    _held["button"] = button if down else None


def click(button="left", x=None, y=None, count=1):
    if x is not None:
        mouse_to(x, y)
        time.sleep(0.01)
    for i in range(1, count + 1):
        mouse_btn(button, True, x, y, i)
        mouse_btn(button, False, x, y, i)


def key(name, mods=()):
    code = KEYS.get(name.lower())
    if code is None:
        return
    flags = 0
    if code in (123, 124, 125, 126):
        flags |= 0x800000 | 0x200000  # fn + numeric-pad flags, as a real keyboard sends
    elif code in (115, 119, 116, 121, 117) or name.lower().startswith("f") and name[1:].isdigit():
        flags |= 0x800000
    for m in mods:
        flags |= MOD.get(m, 0)
    for down in (True, False):
        ev = CG.CGEventCreateKeyboardEvent(None, code, down)
        CG.CGEventSetFlags(ev, flags)
        _post(ev)


def type_text(text):
    for ch in text:
        if ch == "\n":
            key("return")
            continue
        units = (ctypes.c_uint16 * 2)(*[0, 0])
        b = ch.encode("utf-16-le")
        n = len(b) // 2
        for i in range(n):
            units[i] = int.from_bytes(b[2 * i:2 * i + 2], "little")
        for down in (True, False):
            ev = CG.CGEventCreateKeyboardEvent(None, 0, down)
            CG.CGEventKeyboardSetUnicodeString(ev, n, units)
            _post(ev)
        time.sleep(0.004)


PHASE = {"begin": 1, "change": 2, "end": 4}
MOMENTUM = {"mbegin": 1, "mchange": 2, "mend": 3}


def scroll(dx, dy, phase=None):
    # pixel units; positive dy from the phone (finger up) scrolls content down
    ev = CG.CGEventCreateScrollWheelEvent2(None, 0, 2, int(-dy), int(-dx), 0)
    CG.CGEventSetIntegerValueField(ev, 88, 1)  # continuous (trackpad-like)
    if phase in PHASE:
        CG.CGEventSetIntegerValueField(ev, 99, PHASE[phase])
    elif phase in MOMENTUM:
        CG.CGEventSetIntegerValueField(ev, 123, MOMENTUM[phase])
    _post(ev)


# media / hardware keys (volume, brightness, play...) are "system-defined" events,
# created through AppKit via JavaScript-for-Automation (no extra installs)
NX = {"volup": 0, "voldown": 1, "brightup": 2, "brightdown": 3, "mute": 7,
      "play": 16, "next": 17, "prev": 18, "kbdup": 21, "kbddown": 22}
_JXA = """ObjC.import('AppKit');ObjC.import('CoreGraphics');
function k(c,d){var e=$.NSEvent.otherEventWithTypeLocationModifierFlagsTimestampWindowNumberContextSubtypeData1Data2(
14,{x:0,y:0},d?0xa00:0xb00,0,0,null,8,(c<<16)|((d?0xa:0xb)<<8),-1);$.CGEventPost(0,e.CGEvent)}
k(%d,true);k(%d,false);"""


def media(name):
    c = NX.get(name)
    if c is not None:
        subprocess.run(["osascript", "-l", "JavaScript", "-e", _JXA % (c, c)], capture_output=True)


def system(name):
    if name == "launchpad":
        if subprocess.run(["open", "-a", "Apps"], capture_output=True).returncode:
            subprocess.run(["open", "-a", "Launchpad"], capture_output=True)
    elif name == "lock":
        key("q", ["ctrl", "cmd"])
    elif name == "sleepdisplay":
        subprocess.run(["pmset", "displaysleepnow"])
    elif name == "missioncontrol":
        key("up", ["ctrl"])
    elif name == "appexpose":
        key("down", ["ctrl"])
    elif name == "showdesktop":
        key("f11")
    elif name == "notifications":
        # click the clock in the menu bar
        ox, oy, w, h = bounds()
        click("left", ox + w - 40, oy + 12)


def open_target(target):
    target = target.strip()[:500]
    if re.match(r"^https?://", target):
        subprocess.run(["open", target])
    elif target:
        subprocess.run(["open", "-a", target], capture_output=True)


def clip_set(text):
    subprocess.run(["pbcopy"], input=text.encode("utf-8"))


def clip_get():
    return subprocess.run(["pbpaste"], capture_output=True).stdout[:200000]


def handle(a):
    t = a.get("type")
    if DRYRUN:
        print("ACTION", json.dumps(a, sort_keys=True), flush=True)
        return
    with _lock:
        if t == "click":
            x = y = None
            if "x" in a:
                x, y = rel_to_abs(a["x"], a["y"])
            click(a.get("button", "left"), x, y, int(a.get("count", 1)))
        elif t == "move":  # absolute, relative to screen 0..1
            mouse_to(*rel_to_abs(a["x"], a["y"]))
        elif t == "moveby":  # relative, in screen points
            x, y = cursor()
            mouse_to(x + a["dx"], y + a["dy"])
        elif t == "down":
            x = y = None
            if "x" in a:
                x, y = rel_to_abs(a["x"], a["y"])
                mouse_to(x, y)
            mouse_btn(a.get("button", "left"), True, x, y)
        elif t == "up":
            mouse_btn(_held["button"] or "left", False)
        elif t == "scroll":
            scroll(a.get("dx", 0), a.get("dy", 0), a.get("phase"))
        elif t == "key":
            key(a["key"], a.get("mods", []))
        elif t == "text":
            type_text(a["text"][:2000])
        elif t == "media":
            media(a["key"])
        elif t == "system":
            system(a["name"])
        elif t == "open":
            open_target(a["target"])
        elif t == "clipset":
            clip_set(a["text"])


# ---------------------------------------------------------------- Screen
def grab(width, quality):
    if os.environ.get("RC_TESTIMG"):  # test mode: fixed image instead of the real screen
        return open(os.environ["RC_TESTIMG"], "rb").read()
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.jpg")
        subprocess.run(["screencapture", "-x", "-m", "-t", "jpg", p], check=True)
        subprocess.run(["sips", "--resampleWidth", str(width), "-s", "formatOptions",
                        str(quality), p], capture_output=True)
        return open(p, "rb").read()


# ---------------------------------------------------------------- HTTP
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # keep-alive: fewer handshakes, less data
    timeout = 20  # drop dead phone connections instead of leaking threads

    def log_message(self, *a):
        pass

    def _q(self):
        u = urllib.parse.urlparse(self.path)
        return u.path, urllib.parse.parse_qs(u.query)

    def _auth(self, q):
        return secrets.compare_digest(q.get("t", [""])[0], TOKEN)

    def _send(self, code, body=b"", ctype="text/plain", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path, q = self._q()
        if not self._auth(q):
            return self._send(403, b"forbidden")
        if path == "/":
            return self._send(200, open(os.path.join(HERE, "index.html"), "rb").read(),
                              "text/html; charset=utf-8")
        if path == "/frame":
            w = max(320, min(2560, int(q.get("w", ["900"])[0])))
            qual = max(10, min(90, int(q.get("q", ["35"])[0])))
            ox, oy, sw, sh = bounds()
            cx, cy = cursor()
            cur = f"{(cx - ox) / sw:.4f},{(cy - oy) / sh:.4f}"
            try:
                data = grab(w, qual)
            except Exception:
                return self._send(500, b"capture failed (Screen Recording permission?)")
            h = hashlib.md5(data).hexdigest()[:12]
            hdr = {"X-Hash": h, "X-Cursor": cur, "Access-Control-Expose-Headers": "X-Hash, X-Cursor"}
            if q.get("h", [""])[0] == h:
                return self._send(204, extra=hdr)
            return self._send(200, data, "image/jpeg", hdr)
        if path == "/clip":
            return self._send(200, b"" if DRYRUN else clip_get(), "text/plain; charset=utf-8")
        if path == "/ping":
            return self._send(200, b"pong")
        if path == "/cursor":
            ox, oy, sw, sh = bounds()
            cx, cy = cursor()
            return self._send(200, f"{(cx - ox) / sw:.4f},{(cy - oy) / sh:.4f}".encode())
        self._send(404)

    def do_POST(self):
        path, q = self._q()
        if not self._auth(q):
            return self._send(403, b"forbidden")
        n = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(n) or b"[]")
            for a in body if isinstance(body, list) else [body]:
                handle(a)
        except Exception as e:
            return self._send(400, str(e).encode())
        self._send(200, b"ok")


def tailscale_ip():
    """This Mac's Tailscale address (100.64.0.0/10), waiting for it after login."""
    for _ in range(60):
        out = subprocess.run(["ifconfig"], capture_output=True, text=True).stdout
        for ip in re.findall(r"inet (100\.\d+\.\d+\.\d+)", out):
            if 64 <= int(ip.split(".")[1]) <= 127:
                return ip
        time.sleep(2)
    return None


if __name__ == "__main__":
    host = os.environ.get("RC_HOST") or tailscale_ip()
    if not host:
        raise SystemExit("Tailscale is not connected; refusing to start.")
    if not DRYRUN:
        # stop the Mac idle-sleeping while the server runs (a major cause of drop-outs)
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    print(f"Open on phone: http://{host}:{PORT}/?t={TOKEN}", flush=True)
    def watchdog():  # if Tailscale's address changes, exit so launchd restarts us on the new one
        while True:
            time.sleep(30)
            out = subprocess.run(["ifconfig"], capture_output=True, text=True).stdout
            if host not in out and not os.environ.get("RC_HOST"):
                print("Tailscale address changed; restarting", flush=True)
                os._exit(1)
    threading.Thread(target=watchdog, daemon=True).start()
    srv = http.server.ThreadingHTTPServer((host, PORT), H)
    srv.daemon_threads = True
    srv.serve_forever()
