"""User-facing automation helpers for LinuxHotkey."""
import shutil
import subprocess
import time
from contextlib import contextmanager

@contextmanager
def input_lock():
    """Group multiple input operations into one atomic sequence."""
    with _INPUT_LOCK:
        yield

_REGISTRY = {}
_INPUT_LOCK = __import__("threading").RLock()


# Linux input-event key codes (KEY_* from linux/input-event-codes.h).
_KEYCODES = {
    "ESC": 1, "1": 2, "2": 3, "3": 4, "4": 5, "5": 6,
    "6": 7, "7": 8, "8": 9, "9": 10, "0": 11,
    "MINUS": 12, "EQUAL": 13, "BACKSPACE": 14, "TAB": 15,
    "Q": 16, "W": 17, "E": 18, "R": 19, "T": 20, "Y": 21,
    "U": 22, "I": 23, "O": 24, "P": 25, "LEFTBRACE": 26,
    "RIGHTBRACE": 27, "ENTER": 28, "CTRL": 29, "A": 30,
    "S": 31, "D": 32, "F": 33, "G": 34, "H": 35,
    "J": 36, "K": 37, "L": 38, "SEMICOLON": 39,
    "APOSTROPHE": 40, "GRAVE": 41, "SHIFT": 42, "BACKSLASH": 43,
    "Z": 44, "X": 45, "C": 46, "V": 47, "B": 48,
    "N": 49, "M": 50, "COMMA": 51, "DOT": 52, "SLASH": 53,
    "ALT": 56, "SPACE": 57, "CAPSLOCK": 58, "F1": 59,
    "F2": 60, "F3": 61, "F4": 62, "F5": 63, "F6": 64,
    "F7": 65, "F8": 66, "F9": 67, "F10": 68, "NUMLOCK": 69,
    "SCROLLLOCK": 70, "HOME": 102, "UP": 103, "PAGEUP": 104,
    "LEFT": 105, "RIGHT": 106, "END": 107, "DOWN": 108,
    "PAGEDOWN": 109, "INSERT": 110, "DELETE": 111,
    "MUTE": 113,
    "VOLUMEDOWN": 114, "VOLUMEUP": 115, "POWER": 116,
    "PAUSE": 119, "LEFTCTRL": 29, "RIGHTCTRL": 97,
    "RIGHTALT": 100, "RIGHTSHIFT": 54, "SUPER": 125,
    "LEFTSUPER": 125, "RIGHTSUPER": 126,
}


def hotkey(binding, *, when=None):
    """Register a function, optionally gated by a focused-window condition.

    Example: @hotkey("<Control><Alt>e", when=lambda: if_app("org.gnome.TextEditor"))
    The condition is evaluated when the shortcut is triggered.
    """
    if when is not None and not callable(when):
        raise TypeError("when must be a callable returning a truthy or falsy value")

    def decorate(func):
        if func.__name__ in _REGISTRY:
            raise ValueError(f"Duplicate hotkey function name: {func.__name__}")
        _REGISTRY[func.__name__] = {
            "binding": binding,
            "function": func,
            "when": when,
        }
        return func
    return decorate


def snippet(binding, *, when=None):
    """Register a shortcut-triggered snippet, optionally gated by a condition."""
    return hotkey(binding, when=when)

def run(command, *, wait=False, check=False, cwd=None, env=None):
    """Run a command. Pass a list for safer argument handling."""
    kwargs = {"cwd": cwd, "env": env}
    if isinstance(command, str):
        if wait:
            return subprocess.run(command, shell=True, check=check, **kwargs)
        return subprocess.Popen(command, shell=True, **kwargs)
    if wait:
        return subprocess.run(command, check=check, **kwargs)
    return subprocess.Popen(command, **kwargs)


def notify(title, message):
    """Show a GNOME desktop notification (requires notify-send)."""
    if not shutil.which("notify-send"):
        raise RuntimeError("notify-send is missing. Install it with: sudo apt install libnotify-bin")
    return subprocess.run(["notify-send", str(title), str(message)], check=True)



def _ydotool(*args, input_text=None):
    client = str(__import__("pathlib").Path.home() / ".local/bin/ydotool")
    if not __import__("os").path.isfile(client):
        raise RuntimeError(f"ydotool client not found: {client}")

    env = __import__("os").environ.copy()
    env["YDOTOOL_SOCKET"] = "/tmp/.ydotool_socket"

    try:
        return subprocess.run(
            [client, *map(str, args)],
            input=input_text,
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        raise RuntimeError(f"ydotool failed: {detail or exc}") from exc

def type_text(text, *, key_delay_ms=20, start_delay=500):
    """Type text into the focused application."""
    with _INPUT_LOCK:
        if start_delay > 0:
            time.sleep(start_delay / 1000)
        _ydotool(
            "type", "--key-delay", int(key_delay_ms),
            "--file", "-", input_text=str(text)
        )
def _keycode(key):
    name = str(key).strip().upper().replace(" ", "")
    if name in _KEYCODES:
        return _KEYCODES[name]
    if name.startswith("KEY_"):
        name = name[4:]
        if name in _KEYCODES:
            return _KEYCODES[name]
    raise ValueError(f"Unknown key '{key}'. Use a supported key name such as ENTER, A, F5, CTRL, ALT or SPACE.")



def press(*keys, key_delay_ms=12):
    """Press one key or a chord."""
    if not keys:
        raise ValueError("press() needs at least one key")

    codes = [_keycode(key) for key in keys]
    events = [f"{code}:1" for code in codes]
    events += [f"{code}:0" for code in reversed(codes)]

    with _INPUT_LOCK:
        _ydotool("key", "--key-delay", int(key_delay_ms), *events)
def key_down(key):
    """Hold a key down."""
    with _INPUT_LOCK:
        _ydotool("key", f"{_keycode(key)}:1")


def key_up(key):
    """Release a held key."""
    with _INPUT_LOCK:
        _ydotool("key", f"{_keycode(key)}:0")


def click(button="left", *, repeat=1, delay_ms=25):
    """Click the mouse. Supports left, right and middle buttons."""
    buttons = {"left": 0, "right": 1, "middle": 2}
    try:
        code = buttons[str(button).lower()]
    except KeyError as exc:
        raise ValueError(f"Unsupported mouse button: {button}") from exc

    repeat = int(repeat)
    if repeat < 1:
        raise ValueError("repeat must be at least 1")

    with _INPUT_LOCK:
        _ydotool(
            "click", "--repeat", repeat,
            "--next-delay", int(delay_ms), f"0x{0xC0 | code:02X}"
        )

def move_mouse(x, y, *, absolute=True):
    """Move pointer to (x, y)."""
    if not absolute:
        raise NotImplementedError("Relative mouse movement is not yet supported.")

    with _INPUT_LOCK:
        _ydotool(
            "mousemove", "--absolute",
            "--xpos", int(x), "--ypos", int(y)
        )
def sleep(seconds):
    """Pause the current automation function."""
    time.sleep(max(0, float(seconds)))


def _clipboard_types():
    """Return MIME types currently offered by the Wayland clipboard."""
    if not shutil.which("wl-paste"):
        raise RuntimeError("Install wl-clipboard: sudo apt install wl-clipboard")

    output = subprocess.check_output(
        ["wl-paste", "--list-types"],
        text=True,
    )
    return output.splitlines()


def get_clipboard():
    """Read clipboard text only; never decode binary clipboard formats."""
    text_types = (
        "text/plain;charset=utf-8",
        "text/plain",
        "UTF8_STRING",
        "TEXT",
        "STRING",
    )

    with _INPUT_LOCK:
        available = _clipboard_types()

        for mime in text_types:
            if mime in available:
                return subprocess.check_output(
                    ["wl-paste", "--type", mime, "--no-newline"],
                    text=True,
                )

        return None


def set_clipboard(text):
    """Set clipboard text using wl-copy on Wayland."""
    if not shutil.which("wl-copy"):
        raise RuntimeError("Install wl-clipboard: sudo apt install wl-clipboard")

    with _INPUT_LOCK:
        subprocess.run(
            ["wl-copy"],
            input=str(text),
            text=True,
            check=True,
        )


def get_clipboard_data():
    """Save the first available clipboard format as MIME type and raw bytes."""
    with _INPUT_LOCK:
        types = _clipboard_types()

        if not types:
            return None

        mime = types[0]
        data = subprocess.check_output(
            ["wl-paste", "--type", mime, "--no-newline"],
        )

        return mime, data


def set_clipboard_data(snapshot):
    """Restore clipboard data using its original MIME type."""
    if snapshot is None:
        return

    if not shutil.which("wl-copy"):
        raise RuntimeError("Install wl-clipboard: sudo apt install wl-clipboard")

    mime, data = snapshot

    with _INPUT_LOCK:
        subprocess.run(
            ["wl-copy", "--type", mime],
            input=data,
            check=True,
        )
