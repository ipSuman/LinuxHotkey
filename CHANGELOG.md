# LinuxHotkey Changelog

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
