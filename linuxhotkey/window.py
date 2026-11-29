"""Window metadata via the optional LinuxHotkey GNOME Shell extension."""
import json


def _call_extension(method):
    """Call one metadata method on the session D-Bus extension."""
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio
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
            None,
            Gio.DBusCallFlags.NONE,
            3000,
            None,
        )
        return json.loads(result.unpack()[0])
    except Exception as exc:
        raise RuntimeError(
            "Cannot reach the LinuxHotkey Window Info extension. "
            "Install and enable it with install-window-extension.sh, "
            "then try again."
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


def get_active_window():
    """Return the focused window's metadata, or None if no window is focused.

    Requires the optional LinuxHotkey Window Info GNOME Shell extension.
    """
    window = _call_extension("GetActiveWindow")
    return None if window is None else _validate_window(window)


def get_windows():
    """Return metadata for all normal open windows across workspaces.

    Each record includes an ID that is unique for that window's lifetime.
    The ID can later target a specific window even when titles are duplicated.
    Requires the optional GNOME Shell extension.
    """
    windows = _call_extension("GetWindows")
    if not isinstance(windows, list):
        raise RuntimeError("Window Info extension returned an unexpected data format.")
    return [_validate_window(window) for window in windows]
