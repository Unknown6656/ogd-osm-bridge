#!/usr/bin/env python3
"""Start the osmpid-service backend and osmpid-ui frontend together.

Cross-platform launcher (Windows + POSIX). Streams both child processes'
output with a ``[backend]``/``[frontend]`` prefix and terminates both
cleanly on Ctrl+C or when either exits.

Usage:
    python scripts/dev.py
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UI_DIR = REPO_ROOT / "packages" / "osmpid-ui"

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = "4010"
FRONTEND_PORT = "5173"

# Both host spellings need to be in the CORS allowlist: the browser will
# send whichever the user typed in the address bar as the Origin header.
DEV_CORS_ORIGINS = [
    f"http://localhost:{FRONTEND_PORT}",
    f"http://127.0.0.1:{FRONTEND_PORT}",
]

ON_WINDOWS = os.name == "nt"


def _which(*candidates: str) -> str | None:
    for name in candidates:
        found = shutil.which(name)
        if found:
            return found
    return None


def _stream(prefix: str, proc: subprocess.Popen[str]) -> None:
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(f"[{prefix}] {line}")
        sys.stdout.flush()


def _spawn(
    cmd: list[str], cwd: Path, env: dict[str, str] | None = None
) -> subprocess.Popen[str]:
    kwargs: dict[str, object] = {
        "cwd": str(cwd),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "bufsize": 1,
        "text": True,
        "env": env,
    }
    if ON_WINDOWS:
        # New process group so we can signal the whole tree with
        # CTRL_BREAK_EVENT and so Ctrl+C in the parent terminal isn't
        # forwarded automatically — we forward it explicitly below.
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        # New session so os.killpg targets the entire child tree.
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)  # type: ignore[arg-type]


def _terminate(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    try:
        if ON_WINDOWS:
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, OSError):
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    uv = _which("uv")
    if uv is None:
        print("error: `uv` not found on PATH — install from https://docs.astral.sh/uv/", file=sys.stderr)
        return 1

    js_runner = _which("pnpm", "npm")
    if js_runner is None:
        print("error: neither `pnpm` nor `npm` found on PATH", file=sys.stderr)
        return 1

    if not UI_DIR.is_dir():
        print(f"error: UI package not found at {UI_DIR}", file=sys.stderr)
        return 1

    backend_cmd = [
        uv, "run", "uvicorn",
        "osmpid_service.app:create_app",
        "--factory",
        "--reload",
        "--host", BACKEND_HOST,
        "--port", BACKEND_PORT,
    ]
    frontend_cmd = [js_runner, "run", "dev"]

    # pydantic-settings reads list[str] from env as a JSON array.
    backend_env = {
        **os.environ,
        "OSMPID_CORS_ORIGINS": json.dumps(DEV_CORS_ORIGINS),
    }

    print(f"[dev] backend:  {' '.join(backend_cmd)}")
    print(f"[dev] frontend: {' '.join(frontend_cmd)}  (cwd={UI_DIR})")
    print(f"[dev] backend will listen on http://{BACKEND_HOST}:{BACKEND_PORT}")
    print(f"[dev] CORS origins: {', '.join(DEV_CORS_ORIGINS)}")
    print("[dev] press Ctrl+C to stop both")

    backend = _spawn(backend_cmd, REPO_ROOT, env=backend_env)
    try:
        frontend = _spawn(frontend_cmd, UI_DIR)
    except OSError as exc:
        print(f"error: failed to spawn frontend: {exc}", file=sys.stderr)
        _terminate(backend)
        return 1

    threads = [
        threading.Thread(target=_stream, args=("backend", backend), daemon=True),
        threading.Thread(target=_stream, args=("frontend", frontend), daemon=True),
    ]
    for t in threads:
        t.start()

    exit_code = 0
    try:
        while True:
            if backend.poll() is not None:
                print(f"[dev] backend exited with code {backend.returncode}; stopping frontend")
                exit_code = backend.returncode
                _terminate(frontend)
                break
            if frontend.poll() is not None:
                print(f"[dev] frontend exited with code {frontend.returncode}; stopping backend")
                exit_code = frontend.returncode
                _terminate(backend)
                break
            try:
                backend.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                continue
    except KeyboardInterrupt:
        print("\n[dev] Ctrl+C — stopping both")
        _terminate(frontend)
        _terminate(backend)
        exit_code = 130

    for t in threads:
        t.join(timeout=2)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
