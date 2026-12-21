"""Windows development supervisor. Only the owner holds child process handles."""

import json
import msvcrt
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from importlib.util import find_spec
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".run"
STOP = RUN / "stop"
UI = "http://127.0.0.1:5173/"
API = "http://127.0.0.1:8000/api/v1/health"
local = build_opener(ProxyHandler({}))


def acquire(lock):
    lock.seek(0)
    try:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except OSError:
        return False


def prerequisites():
    if sys.prefix == sys.base_prefix or sys.version_info[:2] != (3,12):
        raise RuntimeError("Create .venv using py -3.12 -m venv .venv.")
    required = ["fastapi", "uvicorn", "yaml", "sigma", "reportlab", "dotenv"]
    if any(find_spec(name) is None for name in required):
        raise RuntimeError("Missing Python packages. Install backend/requirements-dev.txt in .venv.")
    node = shutil.which("node")
    if not node or not shutil.which("npm.cmd"):
        raise RuntimeError("Install Node.js 24 with npm.")
    version = subprocess.check_output([node, "--version"], text=True)
    if int(version.strip()[1:].split(".")[0]) < 24:
        raise RuntimeError("Install Node.js 24.")
    if not (ROOT / "frontend/node_modules/vite/bin/vite.js").exists():
        raise RuntimeError("Run npm ci in frontend first.")
    for port in (8000, 5173):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                raise RuntimeError(
                    f"Port {port} is already in use or unavailable."
                ) from None
    return node


def ready():
    try:
        with local.open(API, timeout=2) as api, local.open(UI, timeout=2) as page:
            return (
                json.load(api)["status"] == "healthy" and b"SigmaForge" in page.read()
            )
    except (OSError, ValueError, KeyError):
        return False


def serve():
    node = prerequisites()
    STOP.unlink(missing_ok=True)
    children = []
    commands = {
        "backend": [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--no-access-log",
        ],
        "frontend": [node, "node_modules/vite/bin/vite.js"],
    }
    try:
        for folder, command in commands.items():
            print(f"Starting SigmaForge {folder}...", flush=True)
            children.append(subprocess.Popen(command, cwd=ROOT / folder))
        deadline = time.monotonic() + 90
        started = False
        while not STOP.exists():
            for name, child in zip(commands, children, strict=True):
                if child.poll() is not None:
                    raise RuntimeError(f"The {name} exited. Check its output above.")
            if not started:
                if ready():
                    print(
                        f"Ready at {UI} - keep this window open. Use Stop-SigmaForge.bat to exit.",
                        flush=True,
                    )
                    started = True
                    if not os.getenv("SIGMAFORGE_NO_BROWSER"):
                        if not webbrowser.open(UI):
                            print(f"Open {UI} manually.")
                elif time.monotonic() >= deadline:
                    raise RuntimeError("Services did not become healthy in 90 seconds.")
            time.sleep(0.4)
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
            child.wait()
        STOP.unlink(missing_ok=True)


def main():
    RUN.mkdir(exist_ok=True)
    with (RUN / "launcher.lock").open("a+b") as lock:
        owner = acquire(lock)
        if sys.argv[1] == "stop":
            if not owner:
                STOP.touch()
                for _ in range(60):
                    time.sleep(0.2)
                    if acquire(lock):
                        break
                else:
                    raise RuntimeError("Timed out waiting for the launcher.")
            print("SigmaForge launcher is stopped.")
        elif owner:
            serve()
        else:
            raise RuntimeError("SigmaForge launcher is already running.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped.")
    except Exception as error:
        sys.exit(str(error))
