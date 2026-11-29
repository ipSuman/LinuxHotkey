"""Window metadata and actions via the optional GNOME Shell extension."""
import json


def _call_extension(method, parameters=None, decode_json=True):
    """Call one method on the session D-Bus extension."""
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio
        from gi.repository import GLib
    except (ImportError, ValueError) as exc:
        raise RuntimeError(
            "Window awareness requires PyGObject (python3-gi). "
            "Install it with: sudo apt install python3-gi"
        ) from exc

    try:
        proxy = Gio.DBusProxy.new_for_bus_sync(
            Gio.BusType.SESSION,
            Gio.DBusProxyFlags.NONE,
            None,
            "org.linuxhotkey.WindowInfo",
            "/org/linuxhotkey/WindowInfo",
            "org.linuxhotkey.WindowInfo",
            None,
        )
        result = proxy.call_sync(
            method,
            parameters,
            Gio.DBusCallFlags.NONE,
            3000,
            None,
        )
        value = result.unpack()[0]
        return json.loads(value) if decode_json else value
    except Exception as exc:
        raise RuntimeError(
            f"LinuxHotkey Window Info call {method!r} failed. "
            "Check that the optional GNOME Shell extension is installed, "
            "enabled, and up to date."
        ) from exc


def _validate_window(window):
    """Validate and return one window record from the extension."""
    expected = {
        "id": str,
        "title": str,
        "app_id": str,
        "wm_class": str,
        "x": int,
        "y": int,
        "width": int,
        "height": int,
        "maximized": bool,
        "fullscreen": bool,
    }
    if not isinstance(window, dict) or any(
        key not in window or type(window[key]) is not value_type
        for key, value_type in expected.items()
    ):
        raise RuntimeError("Window Info extension returned an unexpected data format.")
    return window


def _window_action(method, window_id, maximized=None):
    """Run an action against one exact, lifetime-unique window ID."""
    if isinstance(window_id, bool) or not isinstance(window_id, (str, int)):
        raise TypeError("window_id must be a window ID returned by get_windows()")
    window_id = str(window_id)
    if not window_id.isdigit():
        raise ValueError("window_id must be a numeric ID returned by get_windows()")

    try:
        import gi
        gi.require_version("GLib", "2.0")
        from gi.repository import GLib
    except (ImportError, ValueError) as exc:
        raise RuntimeError(
            "Window actions require PyGObject (python3-gi). "
            "Install it with: sudo apt install python3-gi"
        ) from exc

    if maximized is None:
        parameters = GLib.Variant("(s)", (window_id,))
    else:
        if type(maximized) is not bool:
            raise TypeError("maximized must be True or False")
        parameters = GLib.Variant("(sb)", (window_id, maximized))

    result = _call_extension(method, parameters, decode_json=False)
    if type(result) is not bool:
        raise RuntimeError("Window Info extension returned an unexpected action result.")
    return result


def get_active_window():
    """Return the focused window's metadata, or None if no window is focused.

    Requires the optional LinuxHotkey Window Info GNOME Shell extension.
    """
    window = _call_extension("GetActiveWindow")
    return None if window is None else _validate_window(window)


def get_windows():
    """Return metadata for all normal open windows across workspaces.

    Each record includes an ID that is unique for that window's lifetime.
    Use that ID to target the exact window with the window action functions.
    Requires the optional GNOME Shell extension.
    """
    windows = _call_extension("GetWindows")
    if not isinstance(windows, list):
        raise RuntimeError("Window Info extension returned an unexpected data format.")
    return [_validate_window(window) for window in windows]


def focus_window(window_id):
    """Focus the exact window identified by an ID from get_windows().

    Returns False if that window no longer exists.
    """
    return _window_action("FocusWindow", window_id)


def minimize_window(window_id):
    """Minimize the exact window identified by an ID from get_windows().

    Returns False if that window no longer exists.
    """
    return _window_action("MinimizeWindow", window_id)


def maximize_window(window_id, maximized=True):
    """Maximize or restore the exact window identified by its window ID.

    Pass maximized=False to unmaximize (restore) the window. Returns False
    if the target window no longer exists.
    """
    return _window_action("MaximizeWindow", window_id, maximized=maximized)


def close_window(window_id):
    """Request a normal close of the exact window identified by its ID.

    This sends the window manager's close request to the application; it does
    not force-terminate the process. The return value only indicates whether
    the request was sent to a window that still existed.
    """
    return _window_action("CloseWindow", window_id)
