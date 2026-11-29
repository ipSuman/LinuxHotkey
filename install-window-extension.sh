#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
UUID="linuxhotkey-window@ipsuman"
SOURCE="$SOURCE_DIR/packaging/gnome-shell/$UUID"
DEST="$HOME/.local/share/gnome-shell/extensions/$UUID"

if [[ ! -d "$SOURCE" ]]; then
    echo "Window extension source not found: $SOURCE" >&2
    exit 1
fi

if ! command -v gnome-extensions >/dev/null 2>&1; then
    echo "gnome-extensions command not found. Install GNOME Shell Extensions tools first." >&2
    exit 1
fi

# Reload an already-enabled extension so updated D-Bus methods take effect.
gnome-extensions disable "$UUID" >/dev/null 2>&1 || true
mkdir -p "$DEST"
cp "$SOURCE/metadata.json" "$SOURCE/extension.js" "$DEST/"
gnome-extensions enable "$UUID"

echo
echo "LinuxHotkey Window Info extension installed and enabled."
echo "If GNOME does not activate it immediately, log out and back in."
echo "Test from Python with: python3 -c 'from linuxhotkey import get_active_window; print(get_active_window())'"
