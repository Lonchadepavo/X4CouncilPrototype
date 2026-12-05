#!/usr/bin/env python3
"""Desktop window launcher for X4 Council Prototype."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser

CODE_DIR = Path(__file__).resolve().parent
ROOT_DIR = CODE_DIR.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from server import start_server  # noqa: E402


def find_browser_exe() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge"),
        shutil.which("chrome"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return str(c)
    return None


def pick_port(preferred: int = 8780) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            return 0


def main() -> None:
    port = pick_port(8780)
    ctx, httpd, actual_port = start_server(port=port, auto_exit=True)
    url = f"http://127.0.0.1:{actual_port}/"

    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()

    browser = find_browser_exe()
    app_proc: subprocess.Popen | None = None
    if browser:
        profile_dir = ROOT_DIR / "data" / "runtime" / "browser-profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            browser,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1480,900",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-features=msEdgeSidebarV2",
            "--autoplay-policy=no-user-gesture-required",
        ]
        app_proc = subprocess.Popen(cmd, cwd=str(CODE_DIR))
    else:
        webbrowser.open(url)

    # Wait until either the user closes the window (SSE auto-exit) or process exits.
    try:
        while not ctx.stop_event.is_set():
            time.sleep(0.4)
            # If the user opened without browser app mode or closed very fast, keep running until SSE triggers shutdown.
            if app_proc is not None and app_proc.poll() is not None:
                # Give SSE 2.5s in case Edge handed off to an existing process.
                if ctx.broker.client_count() == 0:
                    time.sleep(2.5)
                    if ctx.broker.client_count() == 0:
                        ctx.shutdown()
                        break
    except KeyboardInterrupt:
        ctx.shutdown()


if __name__ == "__main__":
    main()
