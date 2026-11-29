"""LinuxHotkey: Python-first desktop automation for GNOME on Wayland."""

from .window import (
    get_active_window, get_windows, find_window, find_windows,
    focus_window, minimize_window,
    maximize_window, close_window,
)
from .conditions import if_app, if_window

from .api import (
    hotkey, snippet, run, notify, type_text, press,
    key_down, key_up, click, move_mouse, sleep,
    get_clipboard, set_clipboard, input_lock, get_clipboard_data, set_clipboard_data,
)

__all__ = [
    "hotkey", "snippet", "run", "notify", "type_text",
    "press", "key_down", "key_up", "click", "move_mouse",
    "sleep", "get_clipboard", "set_clipboard", "input_lock",
    "get_clipboard_data", "set_clipboard_data", "get_active_window",
    "get_windows", "find_window", "find_windows", "focus_window", "minimize_window", "maximize_window",
    "close_window", "if_app", "if_window",
]
