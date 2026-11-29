import importlib.util
import json
import os
import socket
import threading
import traceback
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import api

BASE = Path.home() / ".config" / "linuxhotkey"
SCRIPTS = BASE / "scripts"
SOCKET = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "linuxhotkey.sock"
LOG = BASE / "linuxhotkey.log"

def log(message):
    BASE.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message.rstrip() + "\n")

_RUN_LOCKS = {}
_LAST_RUN = {}
_RUN_GUARD = threading.Lock()
TRIGGER_COOLDOWN = 1.0

def load_scripts():
    api._REGISTRY.clear()
    SCRIPTS.mkdir(parents=True, exist_ok=True)
    for path in sorted(SCRIPTS.glob("*.py")):
        if path.name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"lh_user_{path.stem}", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            log(f"Loaded {path.name}")
        except Exception:
            log(f"ERROR loading {path.name}:\n{traceback.format_exc()}")

def execute(name):
    item = api._REGISTRY.get(name)
    if not item:
        log(f"Unknown hotkey function: {name}")
        return

    try:
        condition = item.get("when")
        if condition is not None and not condition():
            log(f"SKIP {name}: condition did not match")
            return
    except Exception as exc:
        details = traceback.format_exc()
        log(f"ERROR evaluating condition for {name}: {exc}\\n{details}")
        try:
            api.notify("LinuxHotkey condition error", f"{name}: {exc}")
        except Exception as notify_exc:
            log(f"NOTIFICATION ERROR for {name} condition: {notify_exc}")
        return

    with _RUN_GUARD:
        now = time.monotonic()
        last = _LAST_RUN.get(name, 0.0)

        if now - last < TRIGGER_COOLDOWN:
            log(f"IGNORED {name}: cooldown")
            return

        lock = _RUN_LOCKS.setdefault(name, threading.Lock())

        if not lock.acquire(blocking=False):
            log(f"IGNORED {name}: already running")
            return

        _LAST_RUN[name] = now

    try:
        log(f"RUN {name}")
        item["function"]()
        log(f"OK {name}")
    except Exception as exc:
        details = traceback.format_exc()
        log(f"ERROR in {name}: {exc}\n{details}")
        try:
            api.notify("LinuxHotkey error", f"{name}: {exc}")
        except Exception as notify_exc:
            log(f"NOTIFICATION ERROR for {name}: {notify_exc}")
    finally:
        lock.release()

def serve():
    BASE.mkdir(parents=True, exist_ok=True)
    SCRIPTS.mkdir(parents=True, exist_ok=True)

    # Refuse to disturb a running daemon; remove only a stale socket.
    if SOCKET.exists():
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            probe.settimeout(1)
            probe.connect(str(SOCKET))
            probe.sendall(b"{\"action\":\"ping\"}")
            probe.recv(1024)
        except (ConnectionRefusedError, FileNotFoundError):
            SOCKET.unlink(missing_ok=True)
        except OSError as exc:
            raise RuntimeError(
                f"Cannot safely inspect existing socket {SOCKET}: {exc}"
            ) from exc
        else:
            raise RuntimeError("LinuxHotkey daemon is already running.")
        finally:
            probe.close()

    load_scripts()
    pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="lh-task")
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    socket_inode = None

    try:
        server.bind(str(SOCKET))
        socket_inode = SOCKET.stat().st_ino
        os.chmod(SOCKET, 0o600)
        server.listen(16)
        log(f"LinuxHotkey daemon started; {len(api._REGISTRY)} hotkeys loaded")

        while True:
            conn, _ = server.accept()
            with conn:
                try:
                    data = conn.recv(4096).decode("utf-8")
                    request = json.loads(data)

                    if request.get("action") == "ping":
                        conn.sendall(json.dumps({"ok": True, "pong": True}).encode())

                    elif request.get("action") == "trigger":
                        pool.submit(execute, request.get("name", ""))
                        conn.sendall(json.dumps({"ok": True}).encode())

                    elif request.get("action") == "reload":
                        load_scripts()
                        response = {"ok": True, "hotkeys": list(api._REGISTRY)}
                        conn.sendall(json.dumps(response).encode())

                    elif request.get("action") == "list":
                        result = {
                            key: value["binding"]
                            for key, value in api._REGISTRY.items()
                        }
                        conn.sendall(json.dumps(result).encode())

                    else:
                        conn.sendall(json.dumps({"ok": False, "error": "unknown action"}).encode())

                except Exception as exc:
                    log(f"IPC ERROR: {exc}")
                    try:
                        conn.sendall(
                            json.dumps({"ok": False, "error": str(exc)}).encode()
                        )
                    except Exception:
                        pass

    finally:
        server.close()
        pool.shutdown(wait=True)

        # Remove only the socket created by this daemon.
        try:
            if socket_inode is not None and SOCKET.exists():
                if SOCKET.stat().st_ino == socket_inode:
                    SOCKET.unlink()
        except OSError as exc:
            log(f"Socket cleanup warning: {exc}")

        log("LinuxHotkey daemon stopped")
