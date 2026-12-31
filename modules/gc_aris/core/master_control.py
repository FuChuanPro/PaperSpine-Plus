"""Dual Master Controller registry & live handoff engine for Project #01 (Void Watcher)."""

from __future__ import annotations

import json
import os
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config_loader import ROOT_DIR, discover_codex_executable
from .handoff import compute_project_progress
from .win_silent import hidden_subprocess_kwargs

MASTER_DIR = ROOT_DIR / "00_master_control"
MASTER_CONFIG_PATH = MASTER_DIR / "master_control.json"
MASTER_LOG_PATH = MASTER_DIR / "MASTER_HANDOFF_LOG.md"

_LOCK = threading.Lock()
_HANDOFF_RUNNING = False
_HANDOFF_STATUS_MSG = ""


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_master_control_config() -> dict[str, Any]:
    with _LOCK:
        if not MASTER_CONFIG_PATH.exists():
            return {}
        try:
            data = json.loads(MASTER_CONFIG_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}


def save_master_control_config(data: dict[str, Any]) -> None:
    with _LOCK:
        MASTER_DIR.mkdir(parents=True, exist_ok=True)
        tmp = MASTER_CONFIG_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(MASTER_CONFIG_PATH)


def get_master_session_ids() -> tuple[str, str]:
    cfg = load_master_control_config()
    agy_id = str((cfg.get("antigravity_master") or {}).get("conversation_id") or "8560803e-7072-4c5e-aa0d-c261f8d8ff00")
    cdx_id = str((cfg.get("codex_master") or {}).get("session_id") or "")
    return agy_id, cdx_id


def build_master_control_payload(
    agy_sessions: list[dict[str, Any]],
    codex_sessions: list[dict[str, Any]],
) -> dict[str, Any]:
    cfg = load_master_control_config()
    if not cfg:
        return {}
    agy_id, cdx_id = get_master_session_ids()
    agy_live = next((s for s in agy_sessions if s.get("conversation_id") == agy_id), None)
    cdx_live = next((s for s in codex_sessions if cdx_id and s.get("session_id") == cdx_id), None)

    with _LOCK:
        running_handoff = _HANDOFF_RUNNING
        running_msg = _HANDOFF_STATUS_MSG

    cdx_live_obj = {
        "session_id": cdx_id,
        "state": "responding" if running_handoff else (cdx_live or {}).get("state", "completed" if cdx_id else "idle"),
        "state_label": "正在接收交接优化" if running_handoff else (cdx_live or {}).get("state_label", "在线就绪" if cdx_id else "未建联"),
        "activity": running_msg if running_handoff else (cdx_live or {}).get("current_activity", "GPT 总控已建联待命"),
        "unviewed": bool((cdx_live or {}).get("unviewed_completed", False)),
        "updated_at": (cdx_live or {}).get("updated_at", ""),
    }

    return {
        **cfg,
        "progress": compute_project_progress(cfg, cdx_live_obj),
        "handoff_in_progress": running_handoff,
        "handoff_live_message": running_msg,
        "antigravity_live": {
            "conversation_id": agy_id,
            "state": (agy_live or {}).get("state", "completed"),
            "state_label": (agy_live or {}).get("state_label", "在线就绪"),
            "activity": (agy_live or {}).get("current_activity", "总控在线待命"),
            "unviewed": bool((agy_live or {}).get("unviewed_completed", False)),
            "updated_at": (agy_live or {}).get("updated_at", ""),
        },
        "codex_live": cdx_live_obj,
    }


def trigger_master_handoff(
    instruction: str,
    sandbox: str = "workspace-write",
    on_done: Any = None,
) -> dict[str, Any]:
    """Dispatch a non-blocking `codex exec resume` optimization handoff to the GPT Master Controller."""
    global _HANDOFF_RUNNING, _HANDOFF_STATUS_MSG

    cfg = load_master_control_config()
    cdx_id = str((cfg.get("codex_master") or {}).get("session_id") or "").strip()
    if not cdx_id:
        return {"ok": False, "error": "GPT 总控会话尚未绑定 session_id"}

    codex_exe = discover_codex_executable()
    if not codex_exe:
        return {"ok": False, "error": "未找到本机 codex.exe"}

    if sandbox not in ("read-only", "workspace-write"):
        sandbox = "workspace-write"

    with _LOCK:
        if _HANDOFF_RUNNING:
            return {"ok": False, "error": "当前已有总控交接任务正在执行中，请勿重复触发"}
        _HANDOFF_RUNNING = True
        _HANDOFF_STATUS_MSG = "正在向 GPT 总控派发 Project #01 协同优化交接..."

    next_round = int(cfg.get("round") or 1) + 1
    reply_file = MASTER_DIR / f"codex_round{next_round:02d}_reply.md"
    jsonl_file = MASTER_DIR / f"codex_round{next_round:02d}.jsonl"

    prompt_text = (
        f"【虚空监视者 Project #01 · Round {next_round:02d} 交接任务（来自 Gemini 总控）】\n\n"
        f"请先查看 `00_master_control/master_control.json` 与 `00_master_control/MASTER_HANDOFF_LOG.md` 的最新状态，然后执行本轮交接要求：\n\n"
        f"{instruction.strip() or '请落地 P0-02（子进程超时控制与额度请求去重）并补充可复现自动化测试，完成后汇报改动与验证结果。'}\n\n"
        f"约束提醒：保持深灰夜间毛玻璃与白底黑莫比乌斯环视觉、零 PowerShell 弹窗、只读两个 Harness 原生数据库、不破坏正在运行的 8765 端口服务。"
    )

    def _worker() -> None:
        global _HANDOFF_RUNNING, _HANDOFF_STATUS_MSG
        try:
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            cmd = [
                str(codex_exe),
                "exec",
                "resume",
                "--json",
                "--skip-git-repo-check",
                "-c",
                f'sandbox_mode="{sandbox}"',
                "-o",
                str(reply_file),
                cdx_id,
                "-",
            ]
            def _run_cmd(command: list[str]) -> tuple[int, str]:
                with jsonl_file.open("w", encoding="utf-8") as jfh:
                    proc = subprocess.Popen(
                        command,
                        cwd=str(ROOT_DIR),
                        env=env,
                        stdin=subprocess.PIPE,
                        stdout=jfh,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        **hidden_subprocess_kwargs(),
                    )
                    try:
                        _, err_out = proc.communicate(input=prompt_text, timeout=420)
                        return int(proc.returncode or 0), err_out or ""
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.communicate()
                        return 124, "执行超时（420s），已自动终止子进程"

            rc, stderr_txt = _run_cmd(cmd)
            if rc != 0 and "already has an active writer" in stderr_txt:
                # Desktop app currently holds write lock on the master thread; run cleanly in project partition!
                fallback_cmd = [
                    str(codex_exe),
                    "exec",
                    "--json",
                    "--skip-git-repo-check",
                    "--sandbox",
                    sandbox,
                    "-C",
                    str(ROOT_DIR),
                    "-o",
                    str(reply_file),
                    "-",
                ]
                rc, stderr_txt = _run_cmd(fallback_cmd)

            reply_txt = reply_file.read_text(encoding="utf-8", errors="replace").strip() if reply_file.exists() else ""
            summary = reply_txt.splitlines()[0][:160] if reply_txt else (stderr_txt[:160] if stderr_txt else "GPT 总控本轮已结束")

            cur = load_master_control_config()
            cur["round"] = next_round
            cur["current_turn_owner"] = "gemini"
            cur["handoff_status"] = "completed_by_codex" if rc == 0 else "failed"
            cur["last_handoff_at"] = _now_iso()
            cur["last_handoff_summary"] = f"Round {next_round:02d} GPT 总控执行完成（exit={rc}）：{summary}"
            cur["codex_latest_reply_summary"] = reply_txt[:400] if reply_txt else summary
            save_master_control_config(cur)

            if MASTER_LOG_PATH.exists():
                entry = (
                    f"\n---\n\n## Round {next_round:02d} — {_now_iso()[:10]} | GPT 总控交接回执 (exit={rc})\n\n"
                    f"- **指令**：{instruction.strip()[:240]}\n"
                    f"- **沙箱模式**：`{sandbox}`\n"
                    f"- **回执归档**：`00_master_control/{reply_file.name}`\n"
                    f"- **摘要**：{summary}\n"
                )
                with MASTER_LOG_PATH.open("a", encoding="utf-8") as lfh:
                    lfh.write(entry)
        finally:
            with _LOCK:
                _HANDOFF_RUNNING = False
                _HANDOFF_STATUS_MSG = ""
            if callable(on_done):
                try:
                    on_done()
                except Exception:
                    pass

    threading.Thread(target=_worker, name=f"master-handoff-r{next_round}", daemon=True).start()
    return {
        "ok": True,
        "round": next_round,
        "codex_session_id": cdx_id,
        "sandbox": sandbox,
        "message": f"已向 GPT 总控（{cdx_id[:8]}…）发起 Round {next_round:02d} 协同优化交接",
    }
