"""Detect and auto-launch both local Harnesses (Antigravity / Gemini + Codex / ChatGPT)."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import os
import subprocess
from pathlib import Path
from typing import Any

from .config_loader import discover_codex_executable
from .quota_tracker import discover_antigravity_binaries
from .win_silent import hidden_subprocess_kwargs, list_running_processes_native

DEFAULT_CODEX_AUMID = "OpenAI.Codex_2p2nqsd0c76g0!App"
DEFAULT_AGY_AUMID = "electron.app.Antigravity"

_BIN_CACHE: dict[str, Any] = {"ts": 0.0, "agy": None, "codex": None}


def _get_cached_binaries() -> tuple[dict[str, Any], Path | None]:
    import time
    now = time.monotonic()
    if _BIN_CACHE["agy"] is not None and (now - _BIN_CACHE["ts"]) < 300.0:
        return _BIN_CACHE["agy"], _BIN_CACHE["codex"]
    agy_bins = discover_antigravity_binaries()
    codex_cli = discover_codex_executable()
    _BIN_CACHE.update({"ts": now, "agy": agy_bins, "codex": codex_cli})
    return agy_bins, codex_cli


def _list_running_process_names() -> set[str]:
    if os.name != "nt":
        return set()
    names, _ = list_running_processes_native()
    return names


def _detect_codex_aumid() -> str:
    """Resolve installed OpenAI.Codex MSIX AppUserModelId, falling back to verified default."""
    if os.name != "nt":
        return DEFAULT_CODEX_AUMID
    try:
        cmd = (
            "$p = Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction SilentlyContinue | Select-Object -First 1; "
            "if ($p) { Write-Output ($p.PackageFamilyName + '!App') }"
        )
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", cmd],
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            **hidden_subprocess_kwargs(),
        ).strip()
        if out and "!App" in out:
            return out
    except Exception:
        pass
    return DEFAULT_CODEX_AUMID


def get_harnesses_runtime_status() -> dict[str, Any]:
    procs = _list_running_process_names()
    agy_bins, codex_cli = _get_cached_binaries()

    agy_running = "antigravity.exe" in procs
    codex_running = any(name in procs for name in ("codex.exe", "chatgpt.exe", "codex-code-mode-host.exe"))

    return {
        "antigravity": {
            "running": agy_running,
            "executable": agy_bins.get("desktop_app"),
            "launch_available": bool(agy_bins.get("desktop_app")) or os.name == "nt",
        },
        "codex": {
            "running": codex_running,
            "executable": str(codex_cli) if codex_cli else None,
            "aumid": DEFAULT_CODEX_AUMID,
            "launch_available": os.name == "nt",
        },
    }


def _spawn_detached(cmd: list[str]) -> bool:
    flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
    try:
        subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        return True
    except Exception:
        return False


def ensure_harnesses_running(target: str = "both", force: bool = False) -> dict[str, Any]:
    """Ensure Antigravity and/or Codex Desktop apps are running (idempotent unless force=True)."""
    status = get_harnesses_runtime_status()
    results: dict[str, Any] = {}

    if target in ("both", "antigravity"):
        info = status["antigravity"]
        if info["running"] and not force:
            results["antigravity"] = {"ok": True, "action": "already_running"}
        else:
            exe = info.get("executable")
            launched = False
            method = ""
            if exe and Path(exe).exists():
                launched = _spawn_detached([exe])
                method = exe
            if not launched and os.name == "nt":
                launched = _spawn_detached(["explorer.exe", f"shell:AppsFolder\\{DEFAULT_AGY_AUMID}"])
                method = f"shell:AppsFolder\\{DEFAULT_AGY_AUMID}"
            results["antigravity"] = {
                "ok": launched,
                "action": "launched" if launched else "failed",
                "method": method,
            }

    if target in ("both", "codex"):
        info = status["codex"]
        if info["running"] and not force:
            results["codex"] = {"ok": True, "action": "already_running"}
        else:
            aumid = _detect_codex_aumid()
            launched = False
            method = ""
            if os.name == "nt":
                launched = _spawn_detached(["explorer.exe", f"shell:AppsFolder\\{aumid}"])
                method = f"shell:AppsFolder\\{aumid}"
            if not launched and info.get("executable"):
                launched = _spawn_detached([info["executable"], "app"])
                method = f"{info['executable']} app"
            results["codex"] = {
                "ok": launched,
                "action": "launched" if launched else "failed",
                "method": method,
            }

    return results


if os.name == "nt":
    _U32 = ctypes.WinDLL("user32", use_last_error=True)
    _K32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _K32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _K32.OpenProcess.restype = wintypes.HANDLE
    _K32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    _K32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    _K32.CloseHandle.argtypes = [wintypes.HANDLE]
    _K32.CloseHandle.restype = wintypes.BOOL
    _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _focus_window_by_process_names(target_exe_names: set[str]) -> bool:
    """Instantly bring the main top-level window of a running harness to foreground (<15ms)."""
    if os.name != "nt":
        return False
    found_hwnd = [0]

    def _cb(hwnd: int, _lparam: int) -> bool:
        if not _U32.IsWindowVisible(hwnd):
            return True
        if _U32.GetWindowTextLengthW(hwnd) <= 0:
            return True
        pid = wintypes.DWORD(0)
        _U32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return True
        hproc = _K32.OpenProcess(0x1000, False, pid.value)
        if not hproc:
            return True
        try:
            buf = ctypes.create_unicode_buffer(512)
            sz = wintypes.DWORD(512)
            if _K32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(sz)):
                if Path(buf.value).name.lower() in target_exe_names:
                    found_hwnd[0] = hwnd
                    return False
        finally:
            _K32.CloseHandle(hproc)
        return True

    _U32.EnumWindows(_WNDENUMPROC(_cb), 0)
    hwnd = found_hwnd[0]
    if not hwnd:
        return False

    # Attach to current foreground thread so Windows grants immediate foreground switch (no slow taskbar flash)
    fg_hwnd = _U32.GetForegroundWindow()
    fg_tid = _U32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
    cur_tid = _K32.GetCurrentThreadId()
    attached = False
    if fg_tid and fg_tid != cur_tid:
        attached = bool(_U32.AttachThreadInput(cur_tid, fg_tid, True))
    try:
        if _U32.IsIconic(hwnd):
            _U32.ShowWindow(hwnd, 9)  # SW_RESTORE
        _U32.BringWindowToTop(hwnd)
        _U32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            _U32.AttachThreadInput(cur_tid, fg_tid, False)
    return True


def jump_to_conversation(harness: str, conversation_id: str) -> dict[str, Any]:
    """Instant click-to-jump into a Codex/ChatGPT thread or Antigravity desktop window."""
    if os.name != "nt":
        return {"ok": False, "error": "Windows only"}

    cid = (conversation_id or "").strip()
    if harness in ("codex", "chatgpt"):
        uri = f"codex://threads/{cid}" if cid else "codex://threads/new"
        # Focus existing window first for instant visual response, then route deep link via ShellExecuteW
        focused = _focus_window_by_process_names({"chatgpt.exe", "codex.exe"})
        try:
            ret = int(ctypes.windll.shell32.ShellExecuteW(None, "open", uri, None, None, 1))
            if ret > 32:
                return {"ok": True, "status": "deep_link_dispatched", "focused": focused, "uri": uri, "harness": "codex"}
            ensure_harnesses_running("codex")
            return {"ok": False, "status": "shell_execute_failed", "code": ret, "uri": uri, "harness": "codex"}
        except Exception as exc:
            ensure_harnesses_running("codex")
            return {"ok": False, "status": "fallback_launch", "error": str(exc), "harness": "codex"}

    if harness in ("antigravity", "gemini"):
        # Instant Win32 foreground switch (<15ms) — avoid cold-spawning Antigravity.exe via URI if already open!
        focused = _focus_window_by_process_names({"antigravity.exe"})
        if not focused:
            ensure_harnesses_running("antigravity")
        return {
            "ok": True,
            "status": "window_focused" if focused else "launched_app",
            "focused": focused,
            "harness": "antigravity",
            "conversation_id": cid,
        }

    return {"ok": False, "error": f"Unknown harness: {harness}"}
