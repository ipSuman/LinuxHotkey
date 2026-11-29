# LinuxHotkey Changelog

## Stage 3 — Window Awareness (development)
- Added optional GNOME Shell extension exposing focused-window metadata over session D-Bus.
- Added `get_active_window()` Python API returning a stable window ID, title, application ID, WM class, geometry, maximized and fullscreen state.
- Added `get_windows()` to list normal open windows across workspaces with per-window lifetime-unique IDs.
- Added ID-targeted `focus_window()`, `minimize_window()`, `maximize_window()`, and `close_window()` APIs.
- Added `find_window()` and `find_windows()` to select windows by title, app ID, WM class, and window state; window actions also accept returned window records.
- Window actions fail safely when the target ID no longer exists; close sends a normal application close request and never force-terminates a process.
- Added an explicit installer for the optional extension; it is not enabled automatically by the main installer.
- Added `if_app(*names)` to match the focused app ID or WM class.
- Added `if_window(...)` to condition hotkeys and scripts on window title, app ID, WM class, maximized and fullscreen state.
- Added optional `when=` callable guards to `@hotkey()` and `@snippet()`; conditions are checked at trigger time and false matches are skipped safely.
- Uses GNOME Shell's compositor-side window API instead of relying on unrestricted Wayland introspection.


## v0.3

### Reliability
- Improved daemon startup and shutdown.
- Duplicate-daemon protection and safer socket handling.
- Improved IPC communication and error handling.

### GNOME Integration
- Safer shortcut registration.
- Preserves shortcuts belonging to other applications.

### Clipboard
- MIME-aware clipboard backup and restoration, including PNG images.

### Error Reporting
- Improved script logging and desktop error notifications.

### Compatibility
- Retains both @hotkey() and @snippet() functionality.
- Preserves existing user scripts during upgrades.

## v0.2
- Initial public release.
- Keyboard and mouse automation APIs.
- Clipboard helpers and atomic input sequences.
- Shortcut-triggered text insertion.
