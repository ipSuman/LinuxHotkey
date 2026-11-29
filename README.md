LinuxHotkey — Stage 3 development (based on v0.3)

Python-first automation for Ubuntu GNOME on Wayland.

What's new in v0.3

- "type_text(text)" — type text into the focused application with configurable delays.
- "press("ENTER")" — press a key; "press("CTRL", "A")" presses a chord.
- "key_down()" / "key_up()" — hold and release a key.
- "click("left")" — left, right, and middle mouse clicks.
- "move_mouse(x, y)" — move the pointer to absolute screen coordinates.
- "input_lock()" — group multiple keyboard, mouse, and clipboard operations into one atomic sequence.
- "snippet(binding)" — register a shortcut-triggered text insertion function.
- Improved "ydotool" handling and safer text input through stdin.
- More reliable daemon lifecycle, duplicate-instance protection, and clean shutdown.
- Improved IPC client/server communication and error handling.
- GNOME shortcut registration preserves shortcuts belonging to other applications.
- Script failures are logged and reported through desktop notifications.
- MIME-aware clipboard backup and restoration, including image data.
- Existing user scripts remain preserved during upgrades.
- Both hotkey and snippet decorators remain supported.

Install or upgrade

Extract the ZIP, open a terminal in the "LinuxHotkey" directory, then:

chmod +x install.sh
./install.sh

The installer updates the user-level daemon and leaves your scripts in "~/.config/linuxhotkey/scripts/" intact.

Enable keyboard and mouse injection on Wayland

Install ydotool:

sudo apt update
sudo apt install ydotool

"ydotool" needs its "ydotoold" background daemon and access to "/dev/uinput". Package and service setup can vary by Ubuntu package version. Inspect what your package installed:

command -v ydotool
command -v ydotoold
systemctl list-unit-files | grep -i ydotool
ydotoold --help

If an installed ydotool system service is listed, inspect it before enabling it. Do not run LinuxHotkey itself as root or grant broad input-device permissions casually.

Write a script

Create or edit a ".py" file under:

"~/.config/linuxhotkey/scripts/"

Example:

from linuxhotkey import (
    hotkey, run, notify, type_text, press,
    click, move_mouse, sleep
)

@hotkey("<Control><Alt>h")
def insert_greeting():
    type_text("Hello from LinuxHotkey!")

@hotkey("<Control><Alt>j")
def open_terminal_and_type():
    run(["gnome-terminal"])
    sleep(1)
    type_text("echo LinuxHotkey is running")
    press("ENTER")

@hotkey("<Control><Alt>k")
def mouse_demo():
    move_mouse(500, 400)
    click("left")
    notify("LinuxHotkey", "Mouse action completed")

Atomic input sequences

Use "input_lock()" when several operations must execute together without another LinuxHotkey script interleaving its input:

from linuxhotkey import input_lock, press, type_text, click

with input_lock():
    press("CTRL", "A")
    type_text("Replacement text")
    click("left")

The lock is shared by LinuxHotkey's keyboard, mouse, and clipboard API operations. It does not block physical keyboard or mouse input, or input injected by unrelated applications.

See "scripts/atomic_sequence.py" for a complete hotkey example.

Shortcut-triggered text snippets

"snippet()" is a shortcut decorator for text insertion:

from linuxhotkey import snippet, type_text

@snippet("<Control><Alt>e")
def insert_email():
    type_text("your-email@example.com")

This runs when the registered shortcut is pressed. It is not automatic abbreviation expansion: LinuxHotkey does not monitor all typed characters to detect abbreviations such as ";email".

Register and reload

After creating or editing scripts:

linuxhotkey reload
linuxhotkey register

"reload" updates the running daemon's scripts. "register" updates GNOME's global shortcut registrations.

GNOME accelerator syntax is used for global shortcuts, e.g. "<Control><Alt>h", "<Shift>F10", "<Super>e".

API reference

Function| Description
"hotkey(binding)"| Decorator to bind a Python function to a GNOME shortcut
"snippet(binding)"| Shortcut-triggered text insertion decorator
"run(command, wait=False, check=False)"| Launch a command; use an argument list where possible
"notify(title, message)"| Desktop notification using "notify-send"
"type_text(text, key_delay_ms=20, start_delay=500)"| Type text using ydotool
"press(*keys, key_delay_ms=12)"| Press one key or a chord
"key_down(key)" / "key_up(key)"| Hold and release a key
"click(button="left", repeat=1, delay_ms=25)"| Mouse click
"move_mouse(x, y, absolute=True)"| Move pointer to absolute screen coordinates
"sleep(seconds)"| Delay the current script function
"get_clipboard()" / "set_clipboard(text)"| Clipboard access using Wayland clipboard tools
"get_clipboard_data()" / "set_clipboard_data(snapshot)"| MIME-aware clipboard data backup and restoration
"input_lock()"| Context manager for atomic sequences of LinuxHotkey input operations
"get_active_window()"| Return focused-window ID, title, app ID, WM class, position, size, maximized and fullscreen state
"get_windows()"| List normal open windows across workspaces, each with a lifetime-unique ID
"find_window(...)" / "find_windows(...)"| Find windows by title substring, exact app ID or WM class, and/or maximized/fullscreen state
"focus_window(window_id)"| Focus a window by ID or by passing a window record returned by "find_window(s)"
"minimize_window(window_id)"| Minimize a window by ID or matching window record
"maximize_window(window_id, maximized=True)"| Maximize or restore a window by ID or matching window record
"close_window(window_id)"| Send a normal close request to a window by ID or matching window record; never force-terminates it
"if_app(*names)"| True when the focused app ID or WM class exactly matches any supplied name
"if_window(...)"| True when the focused window matches all supplied title, app ID, WM class, maximized or fullscreen filters

Key names supported by "press()" include letters A–Z, digits 0–9, ENTER, ESC, TAB, SPACE, BACKSPACE, DELETE, INSERT, HOME, END, arrows, PAGEUP/PAGEDOWN, F1–F10, CTRL, ALT, SHIFT, SUPER, and common volume keys.

"press()" sends a chord when multiple keys are passed. Use "type_text()" for arbitrary text.

Window awareness (Stage 3)

Install and enable the optional GNOME Shell extension from the source directory:

chmod +x install-window-extension.sh
./install-window-extension.sh

The extension runs inside GNOME Shell and exposes window metadata and ID-targeted actions over the user session D-Bus. It does not require root privileges. If GNOME does not activate an updated extension immediately, log out and back in.

Use it from a Python script:

from linuxhotkey import get_active_window

window = get_active_window()
if window:
    print(window["id"], window["title"])
    print(window["app_id"], window["wm_class"])
    print(window["x"], window["y"], window["width"], window["height"])
    print("Maximized:", window["maximized"])
    print("Fullscreen:", window["fullscreen"])

The API returns None when no window is focused. Each window has an ID that remains unique for that window's lifetime; it is suitable for targeting that exact window in later window-action APIs. IDs may change after a window closes and a new one opens.

List all normal open windows across workspaces:

```python
from linuxhotkey import get_windows

for window in get_windows():
    print(
        window["id"],
        window["title"],
        window["app_id"] or window["wm_class"],
        window["x"], window["y"], window["width"], window["height"],
    )
```

The optional extension is currently designed for GNOME Shell 45–50. Window details are limited to metadata exposed by Mutter; app IDs may be empty for some XWayland applications.


Window actions (Stage 3)


Use window IDs to act on an exact window. IDs are lifetime-unique and become invalid after that window closes:

```python
from linuxhotkey import (
    get_windows, focus_window, minimize_window,
    maximize_window, close_window,
)

windows = get_windows()
for window in windows:
    print(window["id"], window["title"])

# Use an ID printed above:
window_id = windows[0]["id"]
focus_window(window_id)
minimize_window(window_id)
maximize_window(window_id)             # Maximize
maximize_window(window_id, False)      # Restore / unmaximize

# This asks the application to close normally; it does not force-kill it.
# close_window(window_id)
```

Each action returns True when the target window was found and the request was sent, or False if the ID no longer exists. For `close_window()`, True does not guarantee that the application accepted the close request or has exited. Actions require the optional extension to be installed and up to date. Use IDs from a fresh `get_windows()` call; do not store them for later sessions.

Find windows by application or title instead of looking up IDs:

```python
from linuxhotkey import find_window, find_windows, focus_window, maximize_window

# Find the first Files window by its exact application ID.
files_window = find_window(app_id="org.gnome.Nautilus")
if files_window:
    focus_window(files_window)
    maximize_window(files_window, False)  # Restore

# Find every Text Editor window whose title contains "notes".
editors = find_windows(app_id="org.gnome.TextEditor", title="notes")
for window in editors:
    print(window["id"], window["title"])

# Firefox can also be matched by WM class if its app ID is unavailable.
firefox = find_window(wm_class="firefox_firefox")
if firefox:
    focus_window(firefox)

# You can still pass a numeric/string ID exactly as before.
```

`find_window()` returns the first match or None. If several windows may match, use `find_windows()` to inspect all results. Title matching is a case-insensitive substring; app ID and WM class matching are case-insensitive exact matches. Multiple filters are combined with AND. Window action functions accept either the ID or the complete window record returned by these helpers.

Conditional hotkeys and snippets (Stage 3)

Pass a callable as the optional `when` argument to make LinuxHotkey run a function only when its condition is true. The condition is evaluated when the shortcut is triggered, before the function starts:

```python
from linuxhotkey import hotkey, if_app, if_window, type_text

@hotkey("<Control><Alt>e", when=lambda: if_app("org.gnome.TextEditor"))
def editor_only():
    type_text("Hello from the Text Editor shortcut")

@hotkey(
    "<Control><Alt>f",
    when=lambda: if_window(app_id="org.gnome.TextEditor", title="notes"),
)
def notes_only():
    type_text("This is the notes window")

# Snippets support the same optional condition.
from linuxhotkey import snippet

@snippet("<Control><Alt>m", when=lambda: if_app("org.gnome.Terminal"))
def terminal_snippet():
    type_text("Only inserted in Terminal")
```

- Omit `when` to retain the existing unconditional behavior.
- The condition must be a callable, such as a `lambda` or named function, and should return True/False (truthy/falsy).
- A false condition skips the function and records `SKIP <name>: condition did not match` in the LinuxHotkey log.
- Errors raised while checking a condition are logged and reported with a desktop notification; the action is not run.
- Conditions run at shortcut-trigger time, so they check the window that is focused when you press the shortcut.

Window-based conditions (Stage 3)

Use these helpers inside any hotkey or snippet function to run actions only when the expected application or window is focused:

```python
from linuxhotkey import hotkey, if_app, if_window, type_text

@hotkey("<Control><Alt>t")
def terminal_only():
    if if_app("org.gnome.Terminal", "gnome-terminal-server"):
        type_text("This shortcut ran in Terminal")

@hotkey("<Control><Alt>f")
def firefox_only():
    # Firefox may have an empty app_id, so match its WM class.
    if if_app("firefox_firefox"):
        type_text("Hello from LinuxHotkey")

@hotkey("<Control><Alt>e")
def editor_window_only():
    if if_window(title="Git_dev_01.txt", app_id="org.gnome.TextEditor"):
        type_text("Text Editor condition matched")
```

`if_app(*names)` compares the supplied names case-insensitively and exactly against both `app_id` and `wm_class`. Pass multiple names when an application may expose different identifiers.

`if_window()` combines every supplied filter: `title` is a case-insensitive substring, `app_id` and `wm_class` are case-insensitive exact matches, and `maximized` / `fullscreen` are Boolean state checks. All supplied filters must match. At least one filter is required.

Both helpers query the currently focused window each time they are called. They return False if no window is focused. They require the optional Window Info GNOME Shell extension; extension or D-Bus errors are reported rather than silently treated as a non-match.

Manage and troubleshoot

linuxhotkey list
linuxhotkey reload
linuxhotkey register
systemctl --user status linuxhotkey.service
journalctl --user -u linuxhotkey.service -f
tail -f ~/.config/linuxhotkey/linuxhotkey.log

Wayland limitations

- GNOME owns global shortcut registration; LinuxHotkey does not globally snoop raw keystrokes.
- Keyboard and mouse injection uses ydotool's virtual input device. It must be configured separately and works only where the desktop accepts synthetic input.
- Window awareness and actions use an optional GNOME Shell extension because Wayland does not provide unrestricted window introspection to ordinary applications. Actions target a specific lifetime-unique window ID; close requests are sent normally and never force-terminate applications. The extension does not capture keystrokes or window contents.
- Automatic hotstring detection requires global input monitoring and is not supported by this architecture.
- Never run user automation scripts with "sudo".

Uninstall

systemctl --user disable --now linuxhotkey.service
rm -f ~/.config/systemd/user/linuxhotkey.service ~/.local/bin/linuxhotkey
rm -rf ~/.local/share/linuxhotkey
systemctl --user daemon-reload

Remove LinuxHotkey entries from GNOME Settings > Keyboard > View and Customize Shortcuts > Custom Shortcuts if you no longer need them. Your scripts under "~/.config/linuxhotkey/scripts/" are kept unless you remove that directory yourself.
