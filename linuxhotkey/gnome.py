import ast
import json
import shlex
import subprocess
import sys
from pathlib import Path
from . import api

SCHEMA = "org.gnome.settings-daemon.plugins.media-keys"
CHILD = "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding"
ROOT = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"

def gset(schema, key, value):
    subprocess.run(["gsettings", "set", schema, key, value], check=True)

def register():
    """Safely register LinuxHotkey shortcuts without disturbing others."""
    raw = subprocess.check_output(
        ["gsettings", "get", SCHEMA, "custom-keybindings"],
        text=True
    ).strip()
    existing = ast.literal_eval(raw)

    owned = []
    for path in existing:
        try:
            raw_name = subprocess.check_output(
                ["gsettings", "get", CHILD + ":" + path, "name"],
                text=True
            ).strip()
            name = ast.literal_eval(raw_name)
            if isinstance(name, str) and name.startswith("LinuxHotkey: "):
                owned.append(path)
        except Exception:
            continue

    paths = [path for path in existing if path not in owned]
    used = set(existing)
    script = str(Path.home() / ".local" / "bin" / "linuxhotkey")

    for index, (name, item) in enumerate(api._REGISTRY.items()):
        if index < len(owned):
            path = owned[index]
        else:
            number = 0
            while ROOT + f"custom{number}/" in used:
                number += 1
            path = ROOT + f"custom{number}/"
            used.add(path)

        if path not in paths:
            paths.append(path)

        command = f"{shlex.quote(script)} trigger {shlex.quote(name)}"

        def gv_string(value):
            return json.dumps(str(value), ensure_ascii=False)

        settings = CHILD + ":" + path
        gset(settings, "name", gv_string("LinuxHotkey: " + name))
        gset(settings, "command", gv_string(command))
        gset(settings, "binding", gv_string(item["binding"]))

    gset(SCHEMA, "custom-keybindings", json.dumps(paths))
    return len(api._REGISTRY)
