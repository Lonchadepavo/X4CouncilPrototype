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


def _apply_native_taskbar_icon(ico_path: Path, title_needle: str = "X4 Council Prototype") -> None:
    """Applies crisp DPI-matched native Win32 ICON_BIG/ICON_SMALL directly to the Edge/Chrome --app window."""
    if sys.platform != "win32" or not ico_path.is_file():
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                user32.SetProcessDPIAware()
            except Exception:
                pass

        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        SM_CXICON = 11
        SM_CYICON = 12
        SM_CXSMICON = 49
        SM_CYSMICON = 50

        user32.LoadImageW.restype = wintypes.HANDLE
        user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.SendMessageW.restype = ctypes.c_ssize_t

        big_w = max(32, int(user32.GetSystemMetrics(SM_CXICON) or 48))
        big_h = max(32, int(user32.GetSystemMetrics(SM_CYICON) or 48))
        sm_w = max(16, int(user32.GetSystemMetrics(SM_CXSMICON) or 24))
        sm_h = max(16, int(user32.GetSystemMetrics(SM_CYSMICON) or 24))

        hicon_big = user32.LoadImageW(None, str(ico_path), IMAGE_ICON, big_w, big_h, LR_LOADFROMFILE)
        hicon_small = user32.LoadImageW(None, str(ico_path), IMAGE_ICON, sm_w, sm_h, LR_LOADFROMFILE)
        if not hicon_big and not hicon_small:
            return

        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        applied_hwnds: set[int] = set()

        def _scan_and_set() -> bool:
            found = False

            def _cb(hwnd, _lparam):
                nonlocal found
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if title_needle.lower() in buf.value.lower():
                    found = True
                    if hicon_big:
                        user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
                    if hicon_small:
                        user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
                    applied_hwnds.add(int(hwnd))
                return True

            user32.EnumWindows(WNDENUMPROC(_cb), 0)
            return found

        # Apply once window appears and re-apply briefly in case Chromium overrides it after favicon fetch
        for _ in range(30):
            if _scan_and_set():
                time.sleep(0.8)
                _scan_and_set()
                time.sleep(1.5)
                _scan_and_set()
                break
            time.sleep(0.3)
    except Exception:
        pass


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
        ico_path = CODE_DIR / "assets" / "app-icon.ico"
        if ico_path.is_file():
            threading.Thread(target=_apply_native_taskbar_icon, args=(ico_path,), daemon=True).start()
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
