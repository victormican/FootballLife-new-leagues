"""Small, dependency-free Windows UI driver for the FL27 test copy.

Uses ctypes (Win32 SendInput / SetCursorPos) and Pillow's ImageGrab. No pyautogui,
pynput or OCR packages are needed, so it can automate Select Team on this machine.

Examples:
    python tools/game_ui.py windows
    python tools/game_ui.py launch
    python tools/game_ui.py shot --name select-team-01
    python tools/game_ui.py click --x 640 --y 360
    python tools/game_ui.py key --keys enter
"""

import argparse
import collections
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes

try:
    from PIL import ImageGrab
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Pillow is required for screenshots: " + str(exc))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.environ.get("FL26_GAME") or r"D:\SP Football Life 2027 - pruebas"
START = os.path.join(GAME, "FL 2027 start.exe")
SHOTS = os.path.join(ROOT, "out", "ui")
OCR_PS = os.path.join(ROOT, "tools", "ocr_words.ps1")

SW_RESTORE = 9
WM_CLOSE = 0x0010
ULONG_PTR = ctypes.POINTER(wintypes.ULONG)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0002, 0x0004
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010

VKEYS = {
    "enter": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "tab": 0x09,
    "space": 0x20,
    "back": 0x08,
    "delete": 0x2E,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "f1": 0x70,
    "f2": 0x71,
    "f5": 0x74,
    "f12": 0x7B,
    "ctrl": 0x11,
    "shift": 0x10,
    "alt": 0x12,
}
for _c in "abcdefghijklmnopqrstuvwxyz0123456789":
    VKEYS[_c] = ord(_c.upper())


def _send(inp):
    n = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    if n != 1:
        raise OSError("SendInput failed: " + str(ctypes.get_last_error()))


def key(keys, hold=0.04):
    """Send keys with the legacy Win32 API; FL27 ignores SendInput in this session."""
    names = [k.strip().lower() for k in keys.split("+") if k.strip()]
    codes = [VKEYS.get(k) for k in names]
    if any(c is None for c in codes):
        raise SystemExit(
            "unknown key in %r (use: %s)" % (keys, ", ".join(sorted(VKEYS)))
        )
    scan = [user32.MapVirtualKeyW(c, 0) for c in codes]
    for vk, sc in zip(codes, scan):
        user32.keybd_event(vk, sc, 0, 0)
    time.sleep(hold)
    for vk, sc in reversed(list(zip(codes, scan))):
        user32.keybd_event(vk, sc, 0x0002, 0)


def type_text(text, delay=0.01):
    for ch in text:
        i = INPUT(type=INPUT_KEYBOARD)
        i.ki = KEYBDINPUT(0, ord(ch), KEYEVENTF_UNICODE, 0, None)
        _send(i)
        i = INPUT(type=INPUT_KEYBOARD)
        i.ki = KEYBDINPUT(0, ord(ch), KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0, None)
        _send(i)
        time.sleep(delay)


MOUSEEVENTF_WHEEL = 0x0800


def wheel(notches, x=None, y=None):
    """Scroll the window under the cursor; positive notches go up."""
    if x is not None:
        user32.SetCursorPos(int(x), int(y))
    step = 120 if notches > 0 else -120
    for _ in range(abs(int(notches))):
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, step, 0)
        time.sleep(0.02)


def click(x, y, button="left"):
    if not user32.SetCursorPos(int(x), int(y)):
        raise OSError("SetCursorPos failed")
    down, up = (
        (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)
        if button == "left"
        else (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP)
    )
    for flag in (down, up):
        user32.mouse_event(flag, 0, 0, 0, 0)
        time.sleep(0.03)


def windows():
    result = []
    EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def visit(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if not length:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        rect = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        result.append((hwnd, buf.value, (rect.left, rect.top, rect.right, rect.bottom)))
        return True

    user32.EnumWindows(EnumProc(visit), 0)
    return result


def find_game(part=None):
    needles = (
        [part.lower()]
        if part
        else [
            "football life",
            "fl 2027",
            "fl27",
            "sider",
        ]
    )
    hits = [
        (hwnd, title, rect)
        for hwnd, title, rect in windows()
        if any(n in title.lower() for n in needles)
        and not any(
            n in title.lower()
            for n in (
                "sider",
                "explorador",
                "explorer",
                "launcher",
                "update",
                "microsoft",
                "personal:",
                "edge",
                "chrome",
                "firefox",
            )
        )
    ]
    return hits[0] if hits else None


def focus(hwnd):
    user32.ShowWindow(hwnd, SW_RESTORE)
    fg = user32.GetForegroundWindow()
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    game_thread = user32.GetWindowThreadProcessId(hwnd, None)
    attached = fg_thread != game_thread and user32.AttachThreadInput(
        fg_thread, game_thread, True
    )
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    if attached:
        user32.AttachThreadInput(fg_thread, game_thread, False)
    time.sleep(0.3)


def shot(name=None, hwnd=None, full=False):
    os.makedirs(SHOTS, exist_ok=True)
    if hwnd and not full:
        rect = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        box = (rect.left, rect.top, rect.right, rect.bottom)
    else:
        box = None
    img = ImageGrab.grab(bbox=box, all_screens=True)
    name = name or time.strftime("shot-%Y%m%d-%H%M%S")
    path = os.path.join(SHOTS, name + ".png")
    img.save(path)
    print(path, img.size)
    return path


def ocr(path):
    """Words with bounding boxes from Windows OCR (PowerShell + WinRT), as dicts."""
    out = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            OCR_PS,
            "-Path",
            path,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    ).stdout
    for line in reversed(out.splitlines()):
        if line.lstrip().startswith("["):
            return json.loads(line, strict=False)
    return []


def capture(hwnd=None, full=False, name=None):
    os.makedirs(SHOTS, exist_ok=True)
    box = None
    if hwnd and not full:
        rect = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        box = (rect.left, rect.top, rect.right, rect.bottom)
    img = ImageGrab.grab(bbox=box, all_screens=True)
    name = name or time.strftime("shot-%Y%m%d-%H%M%S")
    path = os.path.join(SHOTS, name + ".png")
    img.save(path)
    return path, ((box[0], box[1]) if box else (0, 0))


def find_word(words, text, contains=False, nth=0):
    hits = [
        w
        for w in words
        if (
            text.lower() in w["text"].lower()
            if contains
            else w["text"].lower() == text.lower()
        )
    ]
    return hits[nth] if len(hits) > nth else None


def find_line(words, text):
    """A name split into several OCR words on one screen line, as a clickable word."""
    rows = collections.defaultdict(list)
    for w in words:
        rows[round(w["y"] / 6)].append(w)
    for row in rows.values():
        phrase = " ".join(w["text"] for w in sorted(row, key=lambda x: x["x"]))
        if text.lower() in phrase.lower():
            return sorted(row, key=lambda x: x["x"])[0]
    return None


def select_team(team, hwnd=None, scroll="down", tries=30):
    """Find a team in the current Select Team list and click it, scrolling if needed."""
    if not hwnd:
        found = find_game()
        hwnd = found[0] if found else None
    if not hwnd:
        raise SystemExit("game window not found")
    focus(hwnd)
    for i in range(tries):
        path, origin = capture(hwnd, False, "select-team-%02d" % i)
        words = ocr(path)
        hit = find_line(words, team) or find_word(words, team, True)
        if hit:
            x = origin[0] + hit["x"] + hit["w"] / 2
            y = origin[1] + hit["y"] + hit["h"] / 2
            print("found", team, "at", int(x), int(y), "in", path)
            click(x, y)
            return True
        key(scroll)
        time.sleep(0.25)
    raise SystemExit("team not found after %d screens: %s" % (tries, team))


def dismiss_update():
    """Click the launcher's update dialog if it is on screen; return True if clicked."""
    for hwnd, title, _rect in windows():
        if not any(n in title.lower() for n in ("launcher", "update", "fl27")):
            continue
        path, _origin = capture(None, True, "launcher-update")
        words = ocr(path)
        hit = find_word(words, "Continue", True) or find_word(words, "Continuar", True)
        if not hit:
            continue
        click(hit["x"] + hit["w"] / 2, hit["y"] + hit["h"] / 2)
        print("dismissed update dialog:", title)
        return True
    return False


def dismiss_gpu_warning():
    """The game's VRAM warning is a small window that waits for Omitir."""
    for hwnd, title, rect in windows():
        if title.strip().lower() != "sp football life 2027":
            continue
        if rect[2] - rect[0] >= 600 or rect[3] - rect[1] >= 300:
            continue
        focus(hwnd)
        key("tab")
        key("tab")
        key("enter")
        print("dismissed GPU warning:", rect)
        return True
    return False


def auto_start(timeout=180):
    """Start the elevated launcher, dismiss its prompts and wait for the real game window."""
    if not os.path.exists(START):
        raise SystemExit("missing launcher: " + START)
    try:
        subprocess.Popen([START], cwd=GAME, close_fds=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) != 740:
            raise
        ps = os.path.join(ROOT, "tools", "game_ui_admin.ps1")
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                ps,
                "auto-start",
            ],
            check=True,
        )
        return
    end = time.time() + timeout
    while time.time() < end:
        dismiss_update()
        dismiss_gpu_warning()
        found = find_game()
        if found:
            width = found[2][2] - found[2][0]
            height = found[2][3] - found[2][1]
            if width >= 600 or height >= 300:
                print("game window:", found[1], found[2])
                return found[0]
        time.sleep(2)
    raise SystemExit("game window did not appear in %ds" % timeout)


def launch(timeout=120):
    if not os.path.exists(START):
        raise SystemExit("missing launcher: " + START)
    try:
        subprocess.Popen([START], cwd=GAME, close_fds=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) != 740:
            raise
        ps = os.path.join(ROOT, "tools", "game_ui_admin.ps1")
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                ps,
                "auto-start",
            ],
            check=True,
        )
        return
    end = time.time() + timeout
    while time.time() < end:
        found = find_game()
        if found and "sider" not in found[1].lower():
            print("window", found[1], found[2])
            return found[0]
        time.sleep(1)
    raise SystemExit("game window did not appear in %ds" % timeout)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("windows")
    sub.add_parser("launch")
    sub.add_parser("auto-start")
    p = sub.add_parser("find")
    p.add_argument("--part")
    p = sub.add_parser("focus")
    p.add_argument("--hwnd", type=int)
    p.add_argument("--part")
    p = sub.add_parser("shot")
    p.add_argument("--name")
    p.add_argument("--hwnd", type=int)
    p.add_argument("--part")
    p.add_argument("--full", action="store_true")
    p = sub.add_parser("key")
    p.add_argument("--keys", required=True)
    p.add_argument("--hwnd", type=int)
    p.add_argument("--part")
    p = sub.add_parser("type")
    p.add_argument("--text", required=True)
    p = sub.add_parser("wheel")
    p.add_argument("--notches", type=int, required=True)
    p.add_argument("--x", type=int)
    p.add_argument("--y", type=int)
    p = sub.add_parser("click")
    p.add_argument("--x", type=int, required=True)
    p.add_argument("--y", type=int, required=True)
    p.add_argument("--button", choices=("left", "right"), default="left")
    p = sub.add_parser("wait")
    p.add_argument("--seconds", type=float, default=1.0)
    p = sub.add_parser("ocr")
    p.add_argument("--name")
    p.add_argument("--hwnd", type=int)
    p.add_argument("--part")
    p.add_argument("--full", action="store_true")
    p = sub.add_parser("select-team")
    p.add_argument("--team", required=True)
    p.add_argument("--scroll", default="down")
    p.add_argument("--tries", type=int, default=30)
    p.add_argument("--hwnd", type=int)
    p = sub.add_parser("click-text")
    p.add_argument("--text", required=True)
    p.add_argument("--contains", action="store_true")
    p.add_argument("--nth", type=int, default=0)
    p.add_argument("--name")
    p.add_argument("--hwnd", type=int)
    p.add_argument("--part")
    p.add_argument("--full", action="store_true")
    a = ap.parse_args()

    if a.cmd == "select-team":
        select_team(a.team, getattr(a, "hwnd", None), a.scroll, a.tries)
        return
    if a.cmd == "windows":
        for hwnd, title, rect in windows():
            print(hex(hwnd), rect, title)
        return
    if a.cmd == "launch":
        launch()
        return
    if a.cmd == "auto-start":
        auto_start()
        return
    if a.cmd == "wait":
        time.sleep(a.seconds)
        return

    hwnd = getattr(a, "hwnd", None)
    if not hwnd and getattr(a, "part", None) is not None:
        found = find_game(a.part)
        hwnd = found[0] if found else None
    if not hwnd and a.cmd in ("focus", "shot", "key"):
        found = find_game()
        hwnd = found[0] if found else None
    if hwnd and a.cmd in ("focus", "shot", "key", "ocr", "click-text"):
        focus(hwnd)

    if a.cmd == "find":
        print(find_game(a.part))
    elif a.cmd == "focus":
        print("focused", hex(hwnd))
    elif a.cmd == "shot":
        shot(a.name, hwnd, a.full)
    elif a.cmd == "key":
        key(a.keys)
    elif a.cmd == "type":
        type_text(a.text)
    elif a.cmd == "wheel":
        wheel(a.notches, a.x, a.y)
    elif a.cmd == "click":
        click(a.x, a.y, a.button)
    elif a.cmd in ("ocr", "click-text"):
        path, origin = capture(hwnd, a.full, a.name)
        words = ocr(path)
        if a.cmd == "ocr":
            rows = []
            for w in sorted(words, key=lambda x: (round(x["y"] / 8), x["x"])):
                rows.append(
                    "%4d,%4d %s" % (w["x"] + origin[0], w["y"] + origin[1], w["text"])
                )
            print(path)
            print("\n".join(rows))
        else:
            w = find_word(words, a.text, a.contains, a.nth)
            if not w:
                raise SystemExit("text not found in " + path + ": " + a.text)
            x = origin[0] + w["x"] + w["w"] / 2
            y = origin[1] + w["y"] + w["h"] / 2
            print("click", a.text, "at", int(x), int(y))
            click(x, y)


if __name__ == "__main__":
    main()
