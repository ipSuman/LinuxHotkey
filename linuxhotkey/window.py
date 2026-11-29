"""Active-window information via the optional LinuxHotkey GNOME Shell extension."""
import json


def get_active_window():
    """Return details for the focused window, or None when no window is focused.

    Requires the optional LinuxHotkey Window Info GNOME Shell extension.
    """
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
            "GetActiveWindow",
            None,
            Gio.DBusCallFlags.NONE,
            3000,
            None,
        )
        payload = result.unpack()[0]
    except Exception as exc:
        raise RuntimeError(
            "Cannot reach the LinuxHotkey Window Info extension. "
            "Install and enable it with install-window-extension.sh, "
            "then try again."
        ) from exc

    try:
        window = json.loads(payload)
    except (TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Window Info extension returned invalid data.") from exc

    if window is None:
        return None

    expected = {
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
