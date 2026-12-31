"""Awwwards SOTD-inspired Obsidian Monochrome Architectural Glass Dashboard for GC-ARIS.

Design Language:
- Deep matte obsidian-graphite canvas (#090A0C) with subtle film grain & soft silver-mist ambient depth
- Pure 1px Swiss architectural bento lattice + frosted glass refraction (blur 24px + cursor-tracking specular sheen)
- Extreme editorial typographic scale contrast (52px ultra-light tabular numerals + 10px tracked mono indices)
- Restrained 95% monochrome palette reserving multicolor prism ONLY for the Gemini-colored GPT logo & P0 Collab border
- 100% native read-state sync from Codex Desktop (`state_5.sqlite` + `.codex-global-state.json`) and
  Antigravity Desktop (`conversation_summaries.db` + `annotations/*.pbtxt`) — unread dots vanish automatically
  the moment you view a conversation inside either Harness!
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .config_loader import ROOT_DIR
from .link_receipt import bind_shared_receipts
from .handoff import mark_viewed, toggle_collab_pin, trigger_live_handoff, trigger_repeat_round
from .harness_launcher import ensure_harnesses_running, get_harnesses_runtime_status, jump_to_conversation
from .master_control import build_master_control_payload, trigger_master_handoff
from .monitor import (
    _annotate_sessions_with_collab_and_viewed,
    list_all_projects,
    list_antigravity_sessions,
    list_associated_codex_sessions,
    summarize_harness_state,
)
from .notifier import DualHarnessWatchdog
from .quota_tracker import get_all_quotas, get_cached_quotas_fast, save_antigravity_manual_snapshot
from .state_manager import append_timeline, init_project, load_state, project_dir_for, save_state

ASSETS_DIR = ROOT_DIR / "assets"
WATCHDOG = DualHarnessWatchdog()
_SERVER_REF: ThreadingHTTPServer | None = None
_QUOTA_LOCK = threading.Lock()
_QUOTA_MEM_CACHE: dict[str, Any] = {}
_QUOTA_REFRESHING = False
_OVERVIEW_LOCK = threading.Lock()
_OVERVIEW_BYTES_CACHE: bytes | None = None


def _refresh_overview_cache_once(force_quota: bool = False) -> bytes:
    global _OVERVIEW_BYTES_CACHE
    payload = build_overview_payload(force_quota=force_quota)
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    with _OVERVIEW_LOCK:
        _OVERVIEW_BYTES_CACHE = raw
    return raw


def _overview_background_loop() -> None:
    import time

    while True:
        try:
            _refresh_overview_cache_once(force_quota=False)
        except Exception:
            pass
        time.sleep(2.5)


def _invalidate_overview_async() -> None:
    threading.Thread(target=_refresh_overview_cache_once, args=(False,), daemon=True).start()


def _refresh_quota_async(force: bool = False) -> None:
    global _QUOTA_REFRESHING
    with _QUOTA_LOCK:
        if _QUOTA_REFRESHING and not force:
            return
        _QUOTA_REFRESHING = True

    def _job() -> None:
        global _QUOTA_MEM_CACHE, _QUOTA_REFRESHING
        try:
            fresh = get_all_quotas(force_refresh=force)
            with _QUOTA_LOCK:
                _QUOTA_MEM_CACHE = fresh
        finally:
            with _QUOTA_LOCK:
                _QUOTA_REFRESHING = False

    threading.Thread(target=_job, name="void-quota-refresh", daemon=True).start()


def _quota_background_loop() -> None:
    import time

    while True:
        _refresh_quota_async(force=False)
        time.sleep(90)


def _get_quotas_nonblocking(force: bool = False) -> dict[str, Any]:
    global _QUOTA_MEM_CACHE
    if force:
        fresh = get_all_quotas(force_refresh=True)
        with _QUOTA_LOCK:
            _QUOTA_MEM_CACHE = fresh
        return fresh
    with _QUOTA_LOCK:
        if _QUOTA_MEM_CACHE:
            return _QUOTA_MEM_CACHE
    # Cold start: return instant disk cache (<2ms) and warm fresh quotas asynchronously
    _refresh_quota_async(force=False)
    return get_cached_quotas_fast()

from .dashboard_ui import DASHBOARD_HTML

def build_overview_payload(force_quota: bool = False) -> dict[str, Any]:
    projects = list_all_projects()
    codex_sessions = list_associated_codex_sessions(limit=24, include_all_local=True)
    agy_sessions = list_antigravity_sessions(limit=20)
    agy_sessions, codex_sessions, collab_sessions = _annotate_sessions_with_collab_and_viewed(
        agy_sessions, codex_sessions, projects
    )
    collab_sessions = bind_shared_receipts(projects, agy_sessions, codex_sessions, collab_sessions)
    return {
        "runtime": get_harnesses_runtime_status(),
        "quotas": _get_quotas_nonblocking(force=force_quota),
        "harnesses": {
            "antigravity": summarize_harness_state(agy_sessions, "Antigravity / Gemini"),
            "codex": summarize_harness_state(codex_sessions, "ChatGPT / Codex"),
        },
        "master_control": build_master_control_payload(agy_sessions, codex_sessions),
        "projects": projects,
        "collab_sessions": collab_sessions,
        "antigravity_sessions": agy_sessions,
        "associated_sessions": codex_sessions,
        "notifications": WATCHDOG.get_status(),
    }


class DashboardHandler(BaseHTTPRequestHandler):
    def _send_bytes(self, data: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, obj: dict[str, Any], status: int = 200) -> None:
        self._send_bytes(
            json.dumps(obj, ensure_ascii=False).encode("utf-8"),
            "application/json; charset=utf-8",
            status=status,
        )

    def _send_html(self, html: str) -> None:
        self._send_bytes(html.encode("utf-8"), "text/html; charset=utf-8", status=HTTPStatus.OK)

    def _serve_asset(self, filename: str, content_type: str) -> None:
        p = ASSETS_DIR / filename
        if not p.exists():
            self._send_json({"error": "Asset not found"}, status=404)
            return
        self._send_bytes(p.read_bytes(), content_type, status=200)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_html(DASHBOARD_HTML)
            return
        if parsed.path in ("/assets/void_watcher_logo.png", "/assets/logo.png"):
            self._serve_asset("void_watcher_logo.png", "image/png")
            return
        if parsed.path in (
            "/assets/void_watcher_16.png",
            "/assets/void_watcher_32.png",
            "/assets/void_watcher_36.png",
            "/assets/void_watcher_48.png",
            "/assets/void_watcher_64.png",
            "/assets/void_watcher_128.png",
        ):
            self._serve_asset(parsed.path.rsplit("/", 1)[-1], "image/png")
            return
        if parsed.path in ("/assets/void_watcher_logo.ico", "/assets/logo.ico", "/favicon.ico"):
            self._serve_asset("void_watcher_logo.ico", "image/x-icon")
            return
        if parsed.path == "/assets/logo.svg":
            self._serve_asset("void_watcher_logo.svg", "image/svg+xml; charset=utf-8")
            return
        if parsed.path == "/assets/logo_mark.svg":
            self._serve_asset("void_watcher_mark.svg", "image/svg+xml; charset=utf-8")
            return
        if parsed.path == "/assets/logo.png":
            self._serve_asset("void_watcher_logo.png", "image/png")
            return
        if parsed.path == "/api/health":
            self._send_json({"ok": True, "service": "gcaris-dashboard"})
            return
        if parsed.path == "/api/overview":
            qs = urllib.parse.parse_qs(parsed.query)
            force = qs.get("refresh_quota", ["0"])[0] in ("1", "true", "yes")
            try:
                if force:
                    raw = _refresh_overview_cache_once(force_quota=True)
                    self._send_bytes(raw, "application/json; charset=utf-8", status=200)
                    return
                with _OVERVIEW_LOCK:
                    cached = _OVERVIEW_BYTES_CACHE
                if cached is not None:
                    self._send_bytes(cached, "application/json; charset=utf-8", status=200)
                    return
                raw = _refresh_overview_cache_once(force_quota=False)
                self._send_bytes(raw, "application/json; charset=utf-8", status=200)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                self._send_json({"ok": False, "error": str(exc)}, status=500)
            return
        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except Exception:
            body = {}

        if parsed.path == "/api/master-control/handoff":
            res = trigger_master_handoff(
                instruction=str(body.get("instruction") or ""),
                sandbox=str(body.get("sandbox") or "workspace-write"),
                on_done=_invalidate_overview_async,
            )
            _invalidate_overview_async()
            self._send_json(res, status=200 if res.get("ok") else 400)
            return
        if parsed.path == "/api/jump-conversation":
            h = str(body.get("harness") or "")
            cid = str(body.get("id") or "")
            threading.Thread(target=jump_to_conversation, args=(h, cid), daemon=True).start()
            self._send_json({"ok": True, "harness": h, "id": cid, "dispatched": True})
            return
        if parsed.path in ("/api/open-folder", "/api/open-file"):
            target = Path(str(body.get("path") or ""))
            if not target.exists():
                self._send_json({"ok": False, "error": "路径不存在"}, status=404)
                return
            try:
                if os.name == "nt":
                    os.startfile(str(target))  # type: ignore[attr-defined]
                else:
                    subprocess.Popen(["open", str(target)])
                self._send_json({"ok": True})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=500)
            return
        if parsed.path == "/api/projects/repeat-round":
            try:
                res = trigger_repeat_round(
                    slug=str(body["slug"]),
                    stage_id=str(body.get("stage_id") or "02_data"),
                    extra=str(body.get("extra") or ""),
                )
                _invalidate_overview_async()
                self._send_json(res, status=200 if res.get("ok") else 400)
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/mark-viewed":
            self._send_json(mark_viewed(str(body.get("kind") or "session"), list(body.get("ids") or [])))
            return
        if parsed.path == "/api/collab/pin":
            res = toggle_collab_pin(str(body.get("session_key") or ""), bool(body.get("pinned", True)))
            _invalidate_overview_async()
            self._send_json(res)
            return
        if parsed.path == "/api/handoff/trigger":
            try:
                res = trigger_live_handoff(
                    slug=str(body["slug"]),
                    stage_key=str(body.get("stage_key") or "") or None,
                    extra=str(body.get("extra") or ""),
                )
                self._send_json(res, status=200 if res.get("ok") else 400)
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/projects/create":
            try:
                title = str(body["title"]).strip()
                slug = str(body.get("slug") or title).strip()
                proj_dir = init_project(
                    slug=slug,
                    title=title,
                    topic=str(body.get("topic") or title),
                    mode=str(body.get("mode") or "gate"),
                    profile=str(body.get("profile") or "general"),
                    constraints=str(body.get("constraints") or ""),
                )
                self._send_json({"ok": True, "project_dir": str(proj_dir)})
                _invalidate_overview_async()
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/projects/set-mode":
            try:
                slug = str(body["slug"])
                mode = str(body["mode"])
                if mode not in ("gate", "auto"):
                    raise ValueError("Invalid mode")
                pdir = project_dir_for(slug)
                st = load_state(pdir)
                st["mode"] = mode
                save_state(pdir, st)
                append_timeline(pdir, "user", st["current_stage"], f"在监控台切换为 {mode} 模式")
                _invalidate_overview_async()
                self._send_json({"ok": True, "slug": slug, "mode": mode})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/projects/set-lifecycle":
            try:
                slug = str(body["slug"])
                phase = str(body.get("lifecycle_phase") or "in_progress")
                if phase not in ("in_progress", "maintenance"):
                    raise ValueError("Invalid lifecycle_phase")
                pdir = project_dir_for(slug)
                st = load_state(pdir)
                st["lifecycle_phase"] = phase
                if phase == "maintenance":
                    st["current_stage"] = "maintenance"
                    if body.get("maintenance_note"):
                        st["maintenance_note"] = str(body["maintenance_note"])
                elif st.get("current_stage") in ("completed", "maintenance"):
                    # Restore to last incomplete stage or final review stage
                    stages = st.get("stages") or {}
                    next_st = next((k for k, v in stages.items() if (v or {}).get("status") != "done"), "06_review")
                    st["current_stage"] = next_st
                save_state(pdir, st)
                append_timeline(pdir, "user", st["current_stage"], f"在监控台将项目切换为 {phase}")
                _invalidate_overview_async()
                self._send_json({"ok": True, "slug": slug, "lifecycle_phase": phase})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/harnesses/launch":
            try:
                target = str(body.get("target") or "both")
                res = ensure_harnesses_running(target=target)
                self._send_json({"ok": True, "results": res, "runtime": get_harnesses_runtime_status()})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/calibrate-antigravity":
            try:
                snap = save_antigravity_manual_snapshot(
                    remaining_percent=float(body["remaining_percent"]),
                    plan=str(body.get("plan") or ""),
                    resets_at_local=str(body.get("resets_at_local") or ""),
                    window_label=str(body.get("window_label") or "5小时/周额度"),
                    model_group=str(body.get("model_group") or "Gemini"),
                    note=str(body.get("note") or ""),
                )
                self._send_json({"ok": True, "snapshot": snap})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        if parsed.path == "/api/notify/test":
            self._send_json(WATCHDOG.send_test())
            return
        if parsed.path == "/api/notify/toggle":
            WATCHDOG.set_enabled(bool(body.get("enabled", True)))
            self._send_json({"ok": True, "status": WATCHDOG.get_status()})
            return
        if parsed.path == "/api/shutdown":
            self._send_json({"ok": True, "message": "Shutting down"})
            WATCHDOG.stop()
            if _SERVER_REF is not None:
                threading.Thread(target=_SERVER_REF.shutdown, daemon=True).start()
            return
        self._send_json({"error": "Not found"}, status=404)


class _ExclusiveHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False


def _native_window_icon_keeper_loop() -> None:
    """Keep the live '虚空监视者 · VOID WATCHER' taskbar HWND stamped with our crisp 32-bit native .ico.
    Because the dashboard server stays alive, the Win32 HICON handles remain valid for the entire session!
    """
    if os.name != "nt":
        return
    import ctypes
    import ctypes.wintypes as wt
    import time

    ico_path = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "VoidWatcher" / "void_watcher_infinity_v6.ico"
    if not ico_path.exists():
        ico_path = ASSETS_DIR / "void_watcher_logo.ico"
    if not ico_path.exists():
        return

    try:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        u32.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
        u32.LoadImageW.restype = wt.HANDLE
        u32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u32.SendMessageW.restype = wt.LPARAM

        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x00000010
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1

        big_w = max(32, int(u32.GetSystemMetrics(11)))
        big_h = max(32, int(u32.GetSystemMetrics(12)))
        sm_w = max(16, int(u32.GetSystemMetrics(49)))
        sm_h = max(16, int(u32.GetSystemMetrics(50)))

        h_big = u32.LoadImageW(None, str(ico_path), IMAGE_ICON, big_w, big_h, LR_LOADFROMFILE)
        h_small = u32.LoadImageW(None, str(ico_path), IMAGE_ICON, sm_w, sm_h, LR_LOADFROMFILE)
        if not h_big and not h_small:
            return

        WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        stamped_hwnds: set[int] = set()

        while True:
            visible_targets: set[int] = set()

            def _cb(hwnd: int, _lp: int) -> bool:
                if u32.IsWindowVisible(hwnd):
                    n = u32.GetWindowTextLengthW(hwnd)
                    if n > 0:
                        buf = ctypes.create_unicode_buffer(n + 1)
                        u32.GetWindowTextW(hwnd, buf, n + 1)
                        if "虚空监视者 · VOID WATCHER" in buf.value:
                            visible_targets.add(hwnd)
                return True

            u32.EnumWindows(WNDENUMPROC(_cb), 0)
            for hwnd in visible_targets:
                if hwnd not in stamped_hwnds:
                    if h_big:
                        u32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_big)
                    if h_small:
                        u32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
                    stamped_hwnds.add(hwnd)
            stamped_hwnds.intersection_update(visible_targets)
            time.sleep(3.0)
    except Exception:
        return


def run_dashboard_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = False,
    enable_notifications: bool = True,
) -> None:
    global _SERVER_REF
    WATCHDOG.set_enabled(enable_notifications)
    WATCHDOG.start()
    threading.Thread(target=_quota_background_loop, name="void-quota-loop", daemon=True).start()
    threading.Thread(target=_overview_background_loop, name="void-overview-loop", daemon=True).start()
    threading.Thread(target=_native_window_icon_keeper_loop, name="void-icon-keeper", daemon=True).start()
    server = _ExclusiveHTTPServer((host, port), DashboardHandler)
    _SERVER_REF = server
    url = f"http://{host}:{port}"
    if sys.stdout is not None:
        try:
            print(
                f"GC-ARIS 双 Harness 实时监控台已启动: {url} (游戏免打扰通知={'开启' if enable_notifications else '关闭'})",
                flush=True,
            )
        except Exception:
            pass
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        WATCHDOG.stop()
        server.server_close()
