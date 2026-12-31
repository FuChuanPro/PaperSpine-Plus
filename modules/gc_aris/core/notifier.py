"""Game-aware Windows notification engine and dual-harness watchdog."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import os
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config_loader import CONFIG_DIR, load_yaml
from .monitor import (
    STATUS_LABELS_ZH,
    _annotate_sessions_with_collab_and_viewed,
    list_all_projects,
    list_antigravity_sessions,
    list_associated_codex_sessions,
)
from .win_silent import hidden_subprocess_kwargs

NOTIF_CONFIG_PATH = CONFIG_DIR / "notifications.yaml"

QUNS_NAMES = {
    1: "QUNS_NOT_PRESENT",
    2: "QUNS_BUSY",
    3: "QUNS_RUNNING_D3D_FULL_SCREEN",
    4: "QUNS_PRESENTATION_MODE",
    5: "QUNS_ACCEPTS_NOTIFICATIONS",
    6: "QUNS_QUIET_TIME",
    7: "QUNS_APP",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_notification_config() -> dict[str, Any]:
    if NOTIF_CONFIG_PATH.exists():
        return load_yaml(NOTIF_CONFIG_PATH)
    return {
        "enabled": True,
        "sound": True,
        "poll_interval_seconds": 3,
        "cooldown_seconds": 15,
        "notify_on_states": ["completed", "waiting_for_user", "quota_exceeded", "failed"],
        "suppress_during_fullscreen_game": True,
        "deliver_suppressed_after_game": True,
        "non_game_fullscreen_allowlist": ["explorer.exe", "chrome.exe", "msedge.exe", "code.exe", "antigravity.exe"],
        "known_game_process_keywords": ["win64-shipping", "genshin", "yuanshen", "valorant", "cs2.exe", "dota2.exe"],
    }


def _query_windows_foreground_info() -> dict[str, Any]:
    """Use documented Win32 APIs (SHQueryUserNotificationState + GetForegroundWindow) to detect gaming."""
    if os.name != "nt":
        return {
            "quns_code": 5,
            "quns_name": "QUNS_ACCEPTS_NOTIFICATIONS",
            "foreground_process": "",
            "foreground_path": "",
            "foreground_fullscreen": False,
        }

    # 1. Official Windows notification state (detects exclusive D3D fullscreen, busy, presentation, quiet time)
    quns_code = 5
    try:
        shell32 = ctypes.windll.shell32
        state_val = ctypes.c_int(5)
        hr = shell32.SHQueryUserNotificationState(ctypes.byref(state_val))
        if hr == 0:
            quns_code = int(state_val.value)
    except Exception:
        quns_code = 5

    # 2. Foreground window process name & borderless-fullscreen geometry check
    proc_name = ""
    proc_path = ""
    is_fullscreen = False
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        hwnd = user32.GetForegroundWindow()
        if hwnd:
            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value:
                PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
                hproc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
                if hproc:
                    try:
                        buf = ctypes.create_unicode_buffer(1024)
                        size = wintypes.DWORD(1024)
                        if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
                            proc_path = buf.value
                            proc_name = Path(proc_path).name.lower()
                    finally:
                        kernel32.CloseHandle(hproc)

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", ctypes.c_long),
                    ("top", ctypes.c_long),
                    ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long),
                ]

            class MONITORINFO(ctypes.Structure):
                _fields_ = [
                    ("cbSize", wintypes.DWORD),
                    ("rcMonitor", RECT),
                    ("rcWork", RECT),
                    ("dwFlags", wintypes.DWORD),
                ]

            win_rect = RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(win_rect)):
                MONITOR_DEFAULTTONEAREST = 2
                hmon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
                if hmon:
                    mi = MONITORINFO()
                    mi.cbSize = ctypes.sizeof(MONITORINFO)
                    if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                        mon_w = max(1, mi.rcMonitor.right - mi.rcMonitor.left)
                        mon_h = max(1, mi.rcMonitor.bottom - mi.rcMonitor.top)
                        win_w = max(0, win_rect.right - win_rect.left)
                        win_h = max(0, win_rect.bottom - win_rect.top)
                        # Borderless fullscreen covers >= 98% of monitor dimensions
                        if win_w >= mon_w * 0.98 and win_h >= mon_h * 0.98:
                            is_fullscreen = True
    except Exception:
        pass

    return {
        "quns_code": quns_code,
        "quns_name": QUNS_NAMES.get(quns_code, f"QUNS_{quns_code}"),
        "foreground_process": proc_name,
        "foreground_path": proc_path,
        "foreground_fullscreen": is_fullscreen,
    }


def detect_foreground_game_state(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Determine whether the user is currently playing a game in the foreground."""
    config = cfg or load_notification_config()
    info = _query_windows_foreground_info()

    allowlist = {str(x).lower() for x in (config.get("non_game_fullscreen_allowlist") or [])}
    game_keywords = [str(x).lower() for x in (config.get("known_game_process_keywords") or [])]

    proc = info["foreground_process"]
    proc_path_l = info["foreground_path"].lower()
    quns = info["quns_code"]
    fs = info["foreground_fullscreen"]

    is_gaming = False
    reason = "桌面正常，可随时弹窗提醒"

    # Rule 1: Explicit known game executable or Steam game folder in foreground
    matched_kw = next((kw for kw in game_keywords if kw and (kw in proc or kw in proc_path_l)), None)
    if matched_kw:
        is_gaming = True
        reason = f"检测到前台游戏进程 ({proc or matched_kw})，已自动免打扰"
    # Rule 2: Official Windows Direct3D Fullscreen / Presentation / Quiet Time
    elif quns == 3:
        is_gaming = True
        reason = f"检测到 Direct3D 独占全屏游戏 ({proc or 'D3D'})，已自动免打扰"
    elif quns == 4:
        is_gaming = True
        reason = "检测到演示模式（Presentation Mode），已自动免打扰"
    elif quns == 6:
        is_gaming = True
        reason = "Windows 专注助手 / 勿扰时段开启，已自动免打扰"
    elif quns == 2 and proc and proc not in allowlist:
        is_gaming = True
        reason = f"检测到全屏独占应用 ({proc})，已自动免打扰"
    # Rule 3: Borderless fullscreen window whose process is NOT in desktop/dev allowlist
    elif fs and proc and proc not in allowlist:
        is_gaming = True
        reason = f"检测到无边框全屏程序 ({proc})，推定为游戏并自动免打扰"

    suppress = bool(config.get("suppress_during_fullscreen_game", True)) and is_gaming
    return {
        **info,
        "is_gaming": is_gaming,
        "can_notify": not suppress,
        "reason": reason,
        "checked_at": _now_iso(),
    }


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def send_windows_toast(title: str, message: str, sound: bool = True) -> dict[str, Any]:
    """Send a native Windows Toast notification via PowerShell WinRT (zero pip dependencies)."""
    if os.name != "nt":
        return {"ok": False, "error": "Windows only"}

    safe_title = _xml_escape(title[:120])
    safe_msg = _xml_escape(message[:260])
    audio_xml = "" if sound else "<audio silent='true'/>"

    ps_script = f"""
$ErrorActionPreference = 'Stop'
try {{
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
    $xmlStr = @"
<toast>
  <visual>
    <binding template="ToastGeneric">
      <text>{safe_title}</text>
      <text>{safe_msg}</text>
    </binding>
  </visual>
  {audio_xml}
</toast>
"@
    $doc = New-Object Windows.Data.Xml.Dom.XmlDocument
    $doc.LoadXml($xmlStr)
    $toast = New-Object Windows.UI.Notifications.ToastNotification $doc
    $appId = '{{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}}\\WindowsPowerShell\\v1.0\\powershell.exe'
    $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId)
    $notifier.Show($toast)
    Write-Output "TOAST_OK"
}} catch {{
    Add-Type -AssemblyName System.Windows.Forms
    $n = New-Object System.Windows.Forms.NotifyIcon
    $n.Icon = [System.Drawing.SystemIcons]::Information
    $n.Visible = $true
    $n.ShowBalloonTip(5000, "{title.replace('"', "'")[:60]}", "{message.replace('"', "'")[:200]}", [System.Windows.Forms.ToolTipIcon]::Info)
    Start-Sleep -Seconds 2
    $n.Dispose()
    Write-Output "BALLOON_OK"
}}
"""
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            **hidden_subprocess_kwargs(),
        )
        out = (proc.stdout or "").strip()
        return {
            "ok": proc.returncode == 0 and ("TOAST_OK" in out or "BALLOON_OK" in out),
            "method": out or "unknown",
            "stderr": (proc.stderr or "").strip()[:300],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


class DualHarnessWatchdog:
    """Background watcher monitoring both Antigravity/Gemini and Codex/GPT for state transitions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._enabled_override: bool | None = None
        self._seen_states: dict[str, str] = {}
        self._last_sent_at: dict[str, float] = {}
        self._pending_while_gaming: list[dict[str, str]] = []
        self._history: list[dict[str, Any]] = []
        self._initialized = False

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="gcaris-watchdog", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._enabled_override = bool(enabled)

    def get_status(self) -> dict[str, Any]:
        cfg = load_notification_config()
        game = detect_foreground_game_state(cfg)
        with self._lock:
            enabled = cfg.get("enabled", True) if self._enabled_override is None else self._enabled_override
            return {
                "enabled": bool(enabled),
                "sound": bool(cfg.get("sound", True)),
                "suppress_during_fullscreen_game": bool(cfg.get("suppress_during_fullscreen_game", True)),
                "game_state": game,
                "pending_count": len(self._pending_while_gaming),
                "history": list(self._history[-12:]),
            }

    def send_test(self) -> dict[str, Any]:
        cfg = load_notification_config()
        game = detect_foreground_game_state(cfg)
        if not game["can_notify"]:
            return {
                "ok": False,
                "suppressed": True,
                "reason": game["reason"],
            }
        res = send_windows_toast(
            "虚空监视者 · VOID WATCHER",
            "桌面通知测试成功！当 Antigravity 或 ChatGPT 完成回复、等待答复或 P0 合作到达交接节点时，将在非游戏状态下提醒你。",
            sound=bool(cfg.get("sound", True)),
        )
        with self._lock:
            self._history.append(
                {
                    "time": _now_iso(),
                    "harness": "system",
                    "title": "测试通知",
                    "message": "手动触发测试弹窗",
                    "delivered": res.get("ok", False),
                    "suppressed": False,
                }
            )
        return res

    def _record_and_maybe_notify(
        self,
        *,
        key: str,
        harness_label: str,
        title: str,
        message: str,
        cfg: dict[str, Any],
        game: dict[str, Any],
    ) -> None:
        now_ts = time.time()
        cooldown = float(cfg.get("cooldown_seconds", 15))
        with self._lock:
            if now_ts - self._last_sent_at.get(key, 0.0) < cooldown:
                return
            self._last_sent_at[key] = now_ts

        if not game["can_notify"]:
            with self._lock:
                self._pending_while_gaming.append(
                    {"harness": harness_label, "title": title, "message": message, "time": _now_iso()}
                )
                self._history.append(
                    {
                        "time": _now_iso(),
                        "harness": harness_label,
                        "title": title,
                        "message": message,
                        "delivered": False,
                        "suppressed": True,
                        "reason": game["reason"],
                    }
                )
            return

        res = send_windows_toast(title, message, sound=bool(cfg.get("sound", True)))
        with self._lock:
            self._history.append(
                {
                    "time": _now_iso(),
                    "harness": harness_label,
                    "title": title,
                    "message": message,
                    "delivered": res.get("ok", False),
                    "suppressed": False,
                }
            )

    def _flush_pending_after_game(self, cfg: dict[str, Any], game: dict[str, Any]) -> None:
        if not game["can_notify"] or not cfg.get("deliver_suppressed_after_game", True):
            return
        with self._lock:
            if not self._pending_while_gaming:
                return
            batch = list(self._pending_while_gaming)
            self._pending_while_gaming.clear()

        if len(batch) == 1:
            item = batch[0]
            send_windows_toast(item["title"], f"[游戏后补发] {item['message']}", sound=bool(cfg.get("sound", True)))
        else:
            summary = "；".join(f"{x['harness']}: {x['message'][:36]}" for x in batch[-3:])
            send_windows_toast(
                f"GC-ARIS 游戏期间有 {len(batch)} 条新进展",
                summary,
                sound=bool(cfg.get("sound", True)),
            )

    def _poll_once(self) -> None:
        cfg = load_notification_config()
        with self._lock:
            enabled = cfg.get("enabled", True) if self._enabled_override is None else self._enabled_override

        game = detect_foreground_game_state(cfg)
        if enabled:
            self._flush_pending_after_game(cfg, game)

        notify_states = set(cfg.get("notify_on_states") or ["completed", "waiting_for_user", "quota_exceeded", "failed"])

        current_snapshot: list[tuple[str, str, str, str, str, bool]] = []
        projects = list_all_projects()
        agy_sessions = list_antigravity_sessions(limit=8)
        codex_sessions = list_associated_codex_sessions(limit=8)
        agy_sessions, codex_sessions, _ = _annotate_sessions_with_collab_and_viewed(
            agy_sessions, codex_sessions, projects
        )

        # 0. Highest Priority (P0): GC-ARIS Collaborative Project Handoffs
        for item in projects:
            slug = item["project"]["slug"]
            title = item["project"]["title"]
            ho = item.get("handoff") or {}
            ho_st = str(ho.get("handoff_status") or "idle")
            # Map handoff states into watchdog transition states
            mapped = "responding" if ho_st == "handing_off" else (
                "waiting_for_user" if ho_st in ("ready_for_codex", "awaiting_gemini", "ready_for_handoff") else ho_st
            )
            current_snapshot.append(
                (
                    f"p0_project:{slug}",
                    "★ P0合作交接",
                    mapped,
                    str(ho.get("handoff_label") or ho.get("handoff_arrow") or ""),
                    title,
                    True,
                )
            )

        # 1. Codex / GPT sessions
        for s in codex_sessions:
            sid = s.get("session_id") or ""
            if sid:
                current_snapshot.append(
                    (
                        f"codex:{sid}",
                        "★ P0合作 · Codex/GPT" if s.get("is_collaborative") else "Codex / GPT",
                        str(s.get("state") or "idle"),
                        str(s.get("current_activity") or ""),
                        str(s.get("cwd") or sid[:10]),
                        bool(s.get("is_collaborative")),
                    )
                )
        # 2. Antigravity / Gemini sessions
        for s in agy_sessions:
            cid = s.get("conversation_id") or ""
            if cid:
                current_snapshot.append(
                    (
                        f"antigravity:{cid}",
                        "★ P0合作 · Antigravity/Gemini" if s.get("is_collaborative") else "Antigravity / Gemini",
                        str(s.get("state") or "idle"),
                        str(s.get("current_activity") or ""),
                        str(s.get("title_preview") or cid[:10]),
                        bool(s.get("is_collaborative")),
                    )
                )

        if not self._initialized:
            for key, _, st, _, _, _ in current_snapshot:
                self._seen_states[key] = st
            self._initialized = True
            return

        for key, harness_label, new_state, activity, label, is_collab in current_snapshot:
            old_state = self._seen_states.get(key)
            self._seen_states[key] = new_state
            if not enabled:
                continue
            if old_state == "responding" and new_state in notify_states:
                zh = STATUS_LABELS_ZH.get(new_state, new_state)
                prefix = "★ " if is_collab and not harness_label.startswith("★") else ""
                toast_title = f"{prefix}{harness_label} · {zh}"
                toast_msg = f"{label[:40]}：{activity[:120]}"
                self._record_and_maybe_notify(
                    key=key,
                    harness_label=harness_label,
                    title=toast_title,
                    message=toast_msg,
                    cfg=cfg,
                    game=game,
                )

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._poll_once()
            except Exception:
                pass
            cfg = load_notification_config()
            interval = max(1.5, float(cfg.get("poll_interval_seconds", 3)))
            self._stop_event.wait(interval)
