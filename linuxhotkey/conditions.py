"""Convenient conditions for the currently focused window."""

from .window import get_active_window


def if_app(*names):
    """Return True when the focused app ID or WM class matches any name.

    Matching is case-insensitive and exact. Pass multiple names to support
    applications that expose different identifiers on different display backends.
    """
    if not names:
        raise ValueError("if_app() needs at least one application ID or WM class")

    expected = set()
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Application names must be non-empty strings")
        expected.add(name.strip().casefold())

    window = get_active_window()
    if window is None:
        return False

    actual = {
        window.get("app_id", "").strip().casefold(),
        window.get("wm_class", "").strip().casefold(),
    }
    actual.discard("")
    return bool(expected & actual)


def if_window(*, title=None, app_id=None, wm_class=None,
              maximized=None, fullscreen=None):
    """Return True when the focused window matches all supplied conditions.

    Title matching is a case-insensitive substring search. App IDs and WM
    classes are case-insensitive exact matches. Boolean state filters are
    exact. At least one condition must be supplied.
    """
    filters = {
        "title": title,
        "app_id": app_id,
        "wm_class": wm_class,
        "maximized": maximized,
        "fullscreen": fullscreen,
    }
    if all(value is None for value in filters.values()):
        raise ValueError("if_window() needs at least one window condition")

    for key in ("title", "app_id", "wm_class"):
        value = filters[key]
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{key} must be a non-empty string")

    for key in ("maximized", "fullscreen"):
        value = filters[key]
        if value is not None and type(value) is not bool:
            raise TypeError(f"{key} must be True, False, or None")

    window = get_active_window()
    if window is None:
        return False

    if title is not None and title.casefold() not in window["title"].casefold():
        return False
    if app_id is not None and app_id.casefold() != window["app_id"].casefold():
        return False
    if wm_class is not None and wm_class.casefold() != window["wm_class"].casefold():
        return False
    if maximized is not None and maximized is not window["maximized"]:
        return False
    if fullscreen is not None and fullscreen is not window["fullscreen"]:
        return False

    return True
