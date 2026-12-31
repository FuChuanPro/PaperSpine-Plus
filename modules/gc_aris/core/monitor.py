"""Real-time monitor for associated GPT/Codex conversation progress and project pipeline status."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config_loader import PROJECTS_DIR, ROOT_DIR
from .handoff import (
    compute_project_handoff_state,
    compute_project_progress,
    is_item_unviewed_completed,
    load_collab_pins,
    load_viewed_state,
    scan_project_v2_artifacts,
)
from .state_manager import list_registered_external_project_dirs, load_state
from .win_silent import list_running_processes_native

STATUS_LABELS_ZH = {
    "responding": "正在回复",
    "completed": "已完成",
    "waiting_for_user": "待回复",
    "quota_exceeded": "额度已耗尽",
    "failed": "执行异常",
    "idle": "空闲/未启动",
}

WAITING_QUESTION_RE = re.compile(
    r"(?:请确认|请选择|请提供|请问|是否需要|需要你确认|等待你|回复我|告诉我是|哪个选项|\?|？)\s*$"
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _normalize_path_str(path_str: str | None) -> str:
    if not path_str:
        return ""
    try:
        return os.path.normcase(os.path.abspath(path_str))
    except Exception:
        return path_str.lower().replace("/", "\\")


def _is_pid_running(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    if os.name == "nt":
        _, pids = list_running_processes_native()
        return int(pid) in pids
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _extract_assistant_text(payload: dict[str, Any]) -> str:
    content = payload.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                txt = item.get("text") or item.get("output_text")
                if isinstance(txt, str):
                    parts.append(txt)
        return "\n".join(parts).strip()
    return ""


def _looks_like_waiting_for_user(text: str) -> bool:
    if not text:
        return False
    tail = text.strip().splitlines()[-1].strip() if text.strip().splitlines() else ""
    if WAITING_QUESTION_RE.search(tail):
        return True
    if any(
        kw in text[-220:]
        for kw in (
            "请确认",
            "请告诉我",
            "需要你确认",
            "需要你提供",
            "等待用户",
            "please confirm",
            "let me know",
            "which option",
        )
    ):
        return True
    return False


def _read_session_header(rollout_path: Path) -> tuple[str | None, str]:
    """Fast O(1) read of line 1 (`session_meta`) without loading huge rollout files."""
    try:
        with rollout_path.open("r", encoding="utf-8", errors="replace") as fh:
            for _ in range(5):
                line = fh.readline()
                if not line:
                    break
                if not line.strip().startswith("{"):
                    continue
                obj = json.loads(line)
                if obj.get("type") == "session_meta" and isinstance(obj.get("payload"), dict):
                    p = obj["payload"]
                    return p.get("id"), str(p.get("cwd") or "")
    except Exception:
        pass
    return None, ""


def _read_tail_lines(path: Path, max_bytes: int = 131072) -> list[str]:
    """Read only the last `max_bytes` of a JSONL file so multi-100MB logs parse in milliseconds."""
    size = path.stat().st_size
    with path.open("rb") as fh:
        if size > max_bytes:
            fh.seek(size - max_bytes)
            raw = fh.read()
            # Drop first partial line after seeking into the middle of a line
            nl = raw.find(b"\n")
            if nl != -1:
                raw = raw[nl + 1 :]
        else:
            raw = fh.read()
    return raw.decode("utf-8", errors="replace").splitlines()


def _extract_question_preview(arguments_raw: Any) -> str:
    """Extract concise human-readable question text from Codex `request_user_input(_async)` arguments."""
    try:
        obj = json.loads(arguments_raw) if isinstance(arguments_raw, str) else arguments_raw
        if isinstance(obj, dict):
            qs = obj.get("questions")
            if isinstance(qs, list) and qs:
                q0 = qs[0]
                if isinstance(q0, dict):
                    txt = str(q0.get("title") or q0.get("question") or q0.get("prompt") or "").strip()
                    if txt:
                        return txt[:90]
            for k in ("question", "title", "prompt", "message"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()[:90]
    except Exception:
        pass
    return ""


def _extract_text_from_content_blocks(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for blk in content:
            if isinstance(blk, dict):
                t = blk.get("text") or blk.get("input_text") or ""
                if isinstance(t, str):
                    parts.append(t)
        return "\n".join(parts)
    return ""


def inspect_codex_rollout_file(rollout_path: Path) -> dict[str, Any]:
    """Parse a Codex session `.jsonl` rollout file (head + tail) into real-time reply state."""
    session_id, cwd = _read_session_header(rollout_path)
    last_task_started_idx = -1
    last_task_ended_idx = -1
    last_active_event_idx = -1
    last_activity = "等待任务事件"
    last_assistant_text = ""
    last_error = ""
    pending_sync_input_calls: dict[str, str] = {}
    pending_async_questions: dict[str, str] = {}
    pending_tool_calls: set[str] = set()
    recent_events: list[dict[str, str]] = []
    token_usage: dict[str, Any] = {}

    # Read up to 256KB tail so long active sessions with an open async question card stay visible
    lines = _read_tail_lines(rollout_path, max_bytes=262144)
    for idx, raw in enumerate(lines):
        if not raw.strip().startswith("{"):
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue

        top_type = obj.get("type", "")
        ts = str(obj.get("timestamp", ""))[:19]
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        p_type = payload.get("type", "")

        if top_type == "session_meta":
            session_id = payload.get("id") or session_id
            cwd = payload.get("cwd") or cwd
        elif top_type == "token_usage_record":
            last_active_event_idx = idx
        elif top_type == "event_msg":
            if p_type == "task_started":
                last_task_started_idx = idx
                last_active_event_idx = idx
                last_activity = "ChatGPT/Codex 正在分析与生成..."
                recent_events.append({"time": ts, "event": "task_started", "detail": last_activity})
            elif p_type == "task_complete":
                last_task_ended_idx = idx
                pending_sync_input_calls.clear()
                pending_async_questions.clear()
                last_activity = "本轮回复已完成"
                recent_events.append({"time": ts, "event": "task_complete", "detail": last_activity})
            elif p_type in ("turn_aborted", "error"):
                last_task_ended_idx = idx
                pending_sync_input_calls.clear()
                pending_async_questions.clear()
                msg = str(payload.get("message") or payload.get("reason") or "任务中断")
                last_error = msg
                last_activity = f"中断: {msg[:80]}"
                recent_events.append({"time": ts, "event": p_type, "detail": last_activity})
            elif p_type == "token_count":
                info = payload.get("info")
                if isinstance(info, dict):
                    token_usage = info.get("total_token_usage") or token_usage
            elif p_type == "item_completed":
                last_active_event_idx = idx
                item = payload.get("item")
                if isinstance(item, dict) and item.get("type") == "UserMessage":
                    utxt = _extract_text_from_content_blocks(item.get("content"))
                    if "<send_user_message_question_reply>" in utxt:
                        for qcid in list(pending_async_questions.keys()):
                            if qcid in utxt:
                                pending_async_questions.pop(qcid, None)
                    elif utxt.strip():
                        pending_async_questions.clear()
                elif not last_activity or last_activity == "等待任务事件":
                    last_activity = "正在连续推进步骤..."
            elif p_type == "agent_message":
                last_active_event_idx = idx
                txt = str(payload.get("message") or "").strip()
                if txt:
                    last_assistant_text = txt
                    last_activity = f"输出回复: {txt[:60]}"
        elif top_type == "response_item":
            if p_type == "reasoning":
                last_active_event_idx = idx
                last_activity = "正在深度推理中..."
                recent_events.append({"time": ts, "event": "reasoning", "detail": last_activity})
            elif p_type in ("function_call", "custom_tool_call"):
                last_active_event_idx = idx
                name = str(payload.get("name") or "tool")
                name_l = name.lower()
                call_id = str(payload.get("call_id") or idx)
                pending_tool_calls.add(call_id)
                if name_l in ("request_user_input_async", "send_user_message_question"):
                    q_preview = _extract_question_preview(payload.get("arguments"))
                    pending_async_questions[call_id] = q_preview or "等待你选择或回复问题"
                    last_activity = f"待输入: {pending_async_questions[call_id]}"
                elif name_l in ("request_user_input", "ask_user", "ask_question", "request_approval"):
                    q_preview = _extract_question_preview(payload.get("arguments"))
                    pending_sync_input_calls[call_id] = q_preview or f"等待用户输入 ({name})"
                    last_activity = f"待输入: {pending_sync_input_calls[call_id]}"
                else:
                    last_activity = f"正在执行工具: {name}"
                recent_events.append({"time": ts, "event": "tool_call", "detail": last_activity})
            elif p_type in ("function_call_output", "custom_tool_call_output"):
                last_active_event_idx = idx
                call_id = str(payload.get("call_id") or "")
                pending_tool_calls.discard(call_id)
                # Synchronous input tool finishes on function_call_output; async question stays pending until user replies!
                pending_sync_input_calls.pop(call_id, None)
                if not pending_sync_input_calls and not pending_async_questions:
                    last_activity = "工具执行完毕，继续推理..."
            elif p_type == "message" and payload.get("role") == "user":
                utxt = _extract_text_from_content_blocks(payload.get("content"))
                if "<send_user_message_question_reply>" in utxt:
                    matched_any = False
                    for qcid in list(pending_async_questions.keys()):
                        if qcid in utxt:
                            pending_async_questions.pop(qcid, None)
                            matched_any = True
                    if not matched_any:
                        pending_async_questions.clear()
                elif utxt.strip():
                    pending_async_questions.clear()
                pending_sync_input_calls.clear()
                last_active_event_idx = idx
            elif p_type in ("message", "agent_message") and payload.get("role", "assistant") == "assistant":
                last_active_event_idx = idx
                txt = _extract_assistant_text(payload)
                if txt:
                    last_assistant_text = txt
                    last_activity = f"生成回复 ({len(txt)} 字)"
                    recent_events.append({"time": ts, "event": "assistant_message", "detail": txt[:80]})

    mtime = rollout_path.stat().st_mtime
    age_seconds = max(0.0, time.time() - mtime)
    project_name = Path(cwd).name if cwd else (session_id or rollout_path.stem)[:12]

    pending_question_text = ""
    if pending_async_questions:
        pending_question_text = list(pending_async_questions.values())[-1]
    elif pending_sync_input_calls:
        pending_question_text = list(pending_sync_input_calls.values())[-1]

    # Determine canonical live state:
    # Unanswered user-input question ALWAYS has highest priority (even if background work/compaction is running!)
    if last_error:
        state = "quota_exceeded" if "usage limit" in last_error.lower() else "failed"
    elif pending_question_text:
        state = "waiting_for_user"
        last_activity = f"待输入: {pending_question_text}"
    elif last_task_started_idx > last_task_ended_idx:
        if age_seconds <= 240:
            state = "responding"
        else:
            state = "waiting_for_user"
            last_activity = f"会话超过 {int(age_seconds)}s 无新事件（可能等待确认或已暂停）"
    elif last_active_event_idx > last_task_ended_idx and age_seconds <= 120:
        # Long-running active conversation whose task_started occurred >256KB ago!
        state = "responding"
        if last_activity == "等待任务事件":
            last_activity = "正在运行中..."
    elif last_task_ended_idx >= 0:
        if _looks_like_waiting_for_user(last_assistant_text):
            state = "waiting_for_user"
            last_activity = "已回复并等待你确认/答复"
        else:
            state = "completed"
    elif last_active_event_idx >= 0:
        if _looks_like_waiting_for_user(last_assistant_text):
            state = "waiting_for_user"
        else:
            state = "completed"
    else:
        state = "idle"

    return {
        "harness": "codex",
        "item_key": f"codex:{session_id or rollout_path.stem}",
        "session_id": session_id or rollout_path.stem,
        "project_name": project_name,
        "cwd": cwd or "",
        "file": str(rollout_path),
        "state": state,
        "state_label": STATUS_LABELS_ZH.get(state, state),
        "current_activity": last_activity,
        "pending_question": pending_question_text or None,
        "last_message_preview": last_assistant_text[-260:] if last_assistant_text else "",
        "error_message": last_error or None,
        "updated_at": datetime.fromtimestamp(mtime, tz=timezone.utc).astimezone().isoformat(timespec="seconds"),
        "updated_epoch": mtime,
        "age_seconds": round(age_seconds, 1),
        "token_usage": token_usage,
        "recent_events": recent_events[-8:],
    }


def _load_codex_native_metadata() -> dict[str, Any]:
    """Read Codex Desktop's own native read-state, real titles, and project names (read-only)."""
    unread_ids: set[str] = set()
    threads_meta: dict[str, dict[str, Any]] = {}
    receipts: dict[str, bool] = {}

    # 1. Read `.codex-global-state.json` -> `electron-thread-read-state-v1`
    cjson = Path.home() / ".codex" / ".codex-global-state.json"
    if cjson.exists():
        try:
            data = json.loads(cjson.read_text(encoding="utf-8", errors="replace"))
            rs = data.get("electron-thread-read-state-v1") or {}
            for _, by_host in (rs.get("unreadByIdentity") or {}).items():
                if isinstance(by_host, dict):
                    for _, lst in by_host.items():
                        if isinstance(lst, list):
                            unread_ids.update(str(x) for x in lst if x)
        except Exception:
            pass

    # 2. Read `state_5.sqlite` (read-only URI) for real titles, projects, archived flag, and read receipts
    db5 = Path.home() / ".codex" / "state_5.sqlite"
    if db5.exists():
        try:
            conn = sqlite3.connect(f"file:{db5}?mode=ro", uri=True, timeout=1.5)
            try:
                proj_map = dict(conn.execute("SELECT id, name FROM projects").fetchall())
            except Exception:
                proj_map = {}
            try:
                for tid, first_unread, _ in conn.execute(
                    "SELECT thread_id, first_unread_turn, last_published_turn FROM thread_read_receipts"
                ).fetchall():
                    receipts[str(tid)] = first_unread is not None
            except Exception:
                pass
            try:
                for tid, title, name, cwd, pid, arch in conn.execute(
                    "SELECT id, title, name, cwd, project_id, archived FROM threads"
                ).fetchall():
                    tid_s = str(tid)
                    disp_title = (str(name or "").strip() or str(title or "").strip()).replace("\n", " ")
                    proj_name = str(proj_map.get(pid) or "").strip()
                    threads_meta[tid_s] = {
                        "title": disp_title,
                        "project_name": proj_name,
                        "cwd": str(cwd or ""),
                        "archived": bool(arch),
                    }
            except Exception:
                pass
            conn.close()
        except Exception:
            pass

    return {
        "unread_ids": unread_ids,
        "receipts": receipts,
        "threads": threads_meta,
    }


def _parse_iso_to_epoch(ts: str) -> float:
    if not ts:
        return 0.0
    try:
        # Handle fractional seconds > 6 digits (e.g. Go/Rust nanosecond timestamps)
        cleaned = re.sub(r"(\.\d{6})\d+", r"\1", ts.strip().replace("Z", "+00:00"))
        return datetime.fromisoformat(cleaned).timestamp()
    except Exception:
        return 0.0


def _load_antigravity_native_metadata() -> dict[str, dict[str, Any]]:
    """Read Antigravity's native `conversation_summaries.db` and `annotations/*.pbtxt` (read-only)."""
    meta: dict[str, dict[str, Any]] = {}

    # 1. Read `conversation_summaries.db` for real titles, native RUNNING status, and last_modified_time
    agdb = Path.home() / ".gemini" / "antigravity" / "conversation_summaries.db"
    if agdb.exists():
        try:
            conn = sqlite3.connect(f"file:{agdb}?mode=ro", uri=True, timeout=1.5)
            rows = conn.execute(
                "SELECT conversation_id, title, status, not_fully_idle, last_modified_time, step_count "
                "FROM conversation_summaries ORDER BY last_modified_time DESC LIMIT 80"
            ).fetchall()
            conn.close()
            for cid, title, status, not_idle, lmt, steps in rows:
                cid_s = str(cid)
                meta[cid_s] = {
                    "title": str(title or "").strip(),
                    "status": str(status or ""),
                    "not_fully_idle": bool(not_idle),
                    "last_modified_epoch": _parse_iso_to_epoch(str(lmt or "")),
                    "step_count": int(steps or 0),
                    "last_user_view_epoch": None,
                }
        except Exception:
            pass

    # 2. Read `annotations/<cid>.pbtxt` for native `last_user_view_time:{seconds:...}`
    ann_dir = Path.home() / ".gemini" / "antigravity" / "annotations"
    if ann_dir.exists():
        for cid_s, rec in meta.items():
            p = ann_dir / f"{cid_s}.pbtxt"
            if not p.exists():
                continue
            try:
                txt = p.read_text(encoding="utf-8", errors="replace")
                m_view = re.search(r"last_user_view_time\s*:\s*\{\s*seconds\s*:\s*(\d+)", txt)
                if m_view:
                    rec["last_user_view_epoch"] = float(m_view.group(1))
                if not rec["title"]:
                    m_title = re.search(r'title\s*:\s*"([^"]+)"', txt)
                    if m_title:
                        rec["title"] = m_title.group(1)
            except Exception:
                pass
    return meta


def list_associated_codex_sessions(
    *,
    project_dir: Path | None = None,
    session_ids: set[str] | None = None,
    workspace_root: Path | None = None,
    limit: int = 24,
    include_all_local: bool = True,
) -> list[dict[str, Any]]:
    """Scan local Codex/ChatGPT sessions with native titles, project names, and native unread state."""
    sess_root = Path.home() / ".codex" / "sessions"
    if not sess_root.exists():
        return []

    native = _load_codex_native_metadata()
    unread_ids = native["unread_ids"]
    receipts = native["receipts"]
    threads_meta = native["threads"]

    target_proj = _normalize_path_str(str(project_dir)) if project_dir else ""
    target_ws = _normalize_path_str(str(workspace_root or ROOT_DIR.parent))
    wanted_ids = {s for s in (session_ids or set()) if s}

    candidates = sorted(
        sess_root.rglob("*.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[: max(50, limit * 2)]

    results: list[dict[str, Any]] = []
    for f in candidates:
        sid_hdr, cwd_hdr = _read_session_header(f)
        norm_cwd = _normalize_path_str(cwd_hdr)
        is_exact_session = bool(sid_hdr and sid_hdr in wanted_ids)
        is_in_project = bool(target_proj and norm_cwd and (norm_cwd == target_proj or norm_cwd.startswith(target_proj + os.sep)))
        is_in_workspace = bool(target_ws and norm_cwd and (norm_cwd == target_ws or norm_cwd.startswith(target_ws + os.sep)))

        if not include_all_local and not (is_exact_session or is_in_project or is_in_workspace):
            continue

        tmeta = threads_meta.get(sid_hdr or "", {})
        if tmeta.get("archived"):
            continue

        try:
            info = inspect_codex_rollout_file(f)
        except Exception:
            continue

        sid = info["session_id"]
        tmeta = threads_meta.get(sid, tmeta)
        # Skip empty ephemeral subagent/untitled threads unless currently running
        if not tmeta.get("title") and sid not in receipts and info["state"] != "responding" and not is_exact_session:
            continue

        if tmeta.get("project_name"):
            info["project_name"] = tmeta["project_name"]
        if tmeta.get("title"):
            info["title"] = tmeta["title"]
        else:
            info["title"] = info["project_name"]

        # Native exact unread dot sync from Codex Desktop!
        if sid in receipts:
            native_unread = bool(receipts[sid]) or (sid in unread_ids)
        else:
            native_unread = sid in unread_ids
        # Never show unread dot while actively responding or waiting for user input (red takes precedence)
        info["native_unread"] = bool(native_unread) and info["state"] not in ("responding", "waiting_for_user")

        if is_exact_session or is_in_project:
            info["match_scope"] = "project"
        elif is_in_workspace:
            info["match_scope"] = "workspace"
        else:
            info["match_scope"] = "independent"
        results.append(info)
        if len(results) >= limit:
            break

    return results


def get_project_live_status(project_dir: Path) -> dict[str, Any]:
    """Combine GC-ARIS `live_status.json`, `state.json`, and Codex session rollout inspection."""
    state = load_state(project_dir)
    live_path = project_dir / "00_meta" / "live_status.json"

    live_data: dict[str, Any] = {}
    if live_path.exists():
        try:
            live_data = json.loads(live_path.read_text(encoding="utf-8"))
        except Exception:
            live_data = {}

    # Guard against stale `responding` state if process already exited
    if live_data.get("state") == "responding":
        pid = live_data.get("pid")
        if pid and not _is_pid_running(int(pid)):
            live_data["state"] = "failed"
            live_data["state_label"] = STATUS_LABELS_ZH["failed"]
            live_data["current_activity"] = "后台 Codex 进程已退出，状态已自动校正"
            live_data["updated_at"] = _now_iso()

    # Check associated Codex sessions in ~/.codex/sessions/
    known_sids = {v for v in (state.get("codex_sessions") or {}).values() if isinstance(v, str) and v}
    associated_sessions = list_associated_codex_sessions(
        project_dir=project_dir,
        session_ids=known_sids,
        limit=8,
        include_all_local=False,
    )

    # Decide unified GPT conversation status for this project
    if live_data.get("state") == "responding":
        gpt_status = live_data
    elif associated_sessions and associated_sessions[0].get("match_scope") == "project" and associated_sessions[0].get("state") == "responding":
        gpt_status = {
            **associated_sessions[0],
            "source": "codex_session_rollout",
            "stage_key": state.get("current_stage"),
        }
    elif live_data:
        gpt_status = dict(live_data)
        # If project is in gate mode and stage finished, explicitly show waiting_for_user
        if gpt_status.get("state") == "completed" and state.get("mode") == "gate":
            gpt_status["awaiting_user_gate"] = True
            gpt_status["gate_note"] = (
                f"当前为人工闸门模式（gate），GPT 已完成 `{gpt_status.get('stage_key')}`，等待你确认后推进至 `{state.get('current_stage')}`。"
            )
    elif associated_sessions and associated_sessions[0].get("match_scope") == "project":
        gpt_status = {
            **associated_sessions[0],
            "source": "codex_session_rollout",
            "stage_key": state.get("current_stage"),
        }
    else:
        # No Codex run yet
        current = state.get("current_stage", "01_proposal")
        is_waiting_gate = state.get("mode") == "gate" and any(
            v.get("status") == "done" for v in (state.get("stages") or {}).values()
        )
        canonical = "waiting_for_user" if is_waiting_gate else "idle"
        gpt_status = {
            "state": canonical,
            "state_label": STATUS_LABELS_ZH[canonical],
            "stage_key": current,
            "session_id": None,
            "current_activity": (
                f"人工闸门等待确认（当前阶段：{current}）"
                if is_waiting_gate
                else f"尚未派发 Codex 任务（当前阶段：{current}，由 Gemini 主导）"
            ),
            "recent_events": [],
            "updated_at": state.get("updated_at") or _now_iso(),
            "source": "state_machine",
        }

    gpt_status.setdefault("state_label", STATUS_LABELS_ZH.get(gpt_status.get("state", "idle"), "未知"))

    return {
        "project": {
            "slug": state["slug"],
            "title": state["title"],
            "mode": state["mode"],
            "profile": state["profile"],
            "current_stage": state["current_stage"],
            "review_round": state.get("review_round", 0),
            "latest_review_score": state.get("latest_review_score"),
            "latest_review_verdict": state.get("latest_review_verdict"),
            "stages": state.get("stages", {}),
            "updated_at": state.get("updated_at"),
        },
        "gpt_progress": gpt_status,
        "associated_sessions": associated_sessions,
    }


def _clean_user_request_text(raw: str) -> str:
    txt = re.sub(r"</?USER_REQUEST>", "", raw or "").strip()
    txt = re.sub(r"\s+", " ", txt)
    return txt[:80]


def _read_antigravity_title(transcript_path: Path) -> str:
    """Read the first USER_INPUT line from transcript.jsonl to label the conversation."""
    try:
        with transcript_path.open("r", encoding="utf-8", errors="replace") as fh:
            for _ in range(15):
                line = fh.readline()
                if not line:
                    break
                if not line.strip().startswith("{"):
                    continue
                obj = json.loads(line)
                if obj.get("type") == "USER_INPUT":
                    return _clean_user_request_text(str(obj.get("content") or ""))
    except Exception:
        pass
    return ""


def inspect_antigravity_transcript(transcript_path: Path) -> dict[str, Any]:
    """Parse an Antigravity `transcript.jsonl` (head + tail) into real-time reply state."""
    cid = transcript_path.parent.parent.parent.name
    title_preview = _read_antigravity_title(transcript_path)
    lines = _read_tail_lines(transcript_path, max_bytes=131072)

    last_step: dict[str, Any] | None = None
    last_model = ""
    last_assistant_text = ""
    tokens: dict[str, Any] = {}
    recent_events: list[dict[str, str]] = []
    saw_ask_question_pending = False

    for raw in lines:
        if not raw.strip().startswith("{"):
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue

        step_type = str(obj.get("type") or "")
        status = str(obj.get("status") or "")
        ts = str(obj.get("created_at") or "")[:19]
        content = str(obj.get("content") or "").strip()
        tool_calls = obj.get("tool_calls")

        if obj.get("model"):
            last_model = str(obj["model"])
        if step_type == "PLANNER_RESPONSE":
            if obj.get("input_tokens") is not None or obj.get("output_tokens") is not None:
                tokens = {
                    "input_tokens": obj.get("input_tokens"),
                    "output_tokens": obj.get("output_tokens"),
                    "cache_read_tokens": obj.get("cache_read_tokens"),
                }
            if content:
                last_assistant_text = content
            has_tc = bool(tool_calls)
            if has_tc:
                tc_names: list[str] = []
                ask_preview = ""
                if isinstance(tool_calls, list):
                    for tc in tool_calls:
                        if isinstance(tc, dict):
                            nm = str(tc.get("name") or tc.get("function", {}).get("name") or "")
                            if nm:
                                tc_names.append(nm)
                            if nm == "ask_question" and not ask_preview:
                                raw_args = tc.get("args") or tc.get("arguments") or tc.get("function", {}).get("arguments")
                                ask_preview = _extract_question_preview(raw_args)
                                if not ask_preview and isinstance(raw_args, dict):
                                    qs = raw_args.get("questions")
                                    if isinstance(qs, str):
                                        ask_preview = _extract_question_preview(f'{{"questions":{qs}}}')
                if "ask_question" in tc_names:
                    saw_ask_question_pending = True
                    detail = f"待回复: {ask_preview}" if ask_preview else "Antigravity 已弹出提问，等待你选择/答复"
                else:
                    saw_ask_question_pending = False
                    detail = f"调用工具: {', '.join(tc_names[:3])}" if tc_names else "正在调用工具..."
            else:
                saw_ask_question_pending = False
                detail = f"回复完成: {content[:60]}" if content else "生成回复"
            recent_events.append({"time": ts, "event": step_type, "detail": detail})
        elif step_type == "USER_INPUT":
            saw_ask_question_pending = False
            recent_events.append({"time": ts, "event": "USER_INPUT", "detail": _clean_user_request_text(content)[:60]})
        elif step_type == "GENERIC":
            if status == "RUNNING":
                recent_events.append({"time": ts, "event": "TOOL_RUNNING", "detail": "工具执行中..."})
            else:
                recent_events.append({"time": ts, "event": "TOOL_DONE", "detail": "工具步骤完成"})

        elif step_type == "SYSTEM_MESSAGE":
            # Ignore passive system notices (e.g. server restart broadcasts) when determining reply state
            continue

        last_step = obj

    mtime = transcript_path.stat().st_mtime
    age_seconds = max(0.0, time.time() - mtime)

    state = "idle"
    activity = "暂无对话事件"
    if last_step:
        lt = str(last_step.get("type") or "")
        ls = str(last_step.get("status") or "")
        has_tc = bool(last_step.get("tool_calls"))

        if saw_ask_question_pending:
            state = "waiting_for_user"
            activity = "Antigravity 已弹出提问，等待你选择/答复"
        elif lt == "GENERIC" and ls == "RUNNING":
            state = "responding"
            activity = "Gemini 正在执行终端/文件工具..."
        elif lt == "USER_INPUT":
            state = "responding" if age_seconds <= 180 else "waiting_for_user"
            activity = "收到用户输入，Gemini 正在思考..." if state == "responding" else "等待 Gemini 响应"
        elif lt == "PLANNER_RESPONSE" and (ls != "DONE" or has_tc):
            state = "responding" if age_seconds <= 180 else "waiting_for_user"
            activity = "Gemini 正在调用工具推进任务..." if state == "responding" else "工具执行停留，可能需要确认"
        elif lt == "GENERIC" and ls == "DONE":
            if age_seconds <= 90:
                state = "responding"
                activity = "工具已完成，Gemini 正在汇总回复..."
            else:
                state = "completed"
                activity = "最近一步工具已结束"
        elif lt == "PLANNER_RESPONSE" and ls == "DONE" and not has_tc:
            if _looks_like_waiting_for_user(last_assistant_text):
                state = "waiting_for_user"
                activity = "Gemini 已回复并等待你确认/选择"
            else:
                state = "completed"
                activity = "本轮回复已完成"
        else:
            state = "completed" if age_seconds > 60 else "responding"
            activity = f"最新步骤: {lt} ({ls})"

    return {
        "harness": "antigravity",
        "item_key": f"antigravity:{cid}",
        "conversation_id": cid,
        "title_preview": title_preview or f"对话 {cid[:8]}",
        "model": last_model or "Gemini",
        "state": state,
        "state_label": STATUS_LABELS_ZH.get(state, state),
        "current_activity": activity,
        "last_message_preview": last_assistant_text[-260:] if last_assistant_text else "",
        "token_usage": tokens,
        "updated_at": datetime.fromtimestamp(mtime, tz=timezone.utc).astimezone().isoformat(timespec="seconds"),
        "updated_epoch": mtime,
        "age_seconds": round(age_seconds, 1),
        "recent_events": recent_events[-8:],
    }


def list_antigravity_sessions(limit: int = 16) -> list[dict[str, Any]]:
    """List recent Antigravity/Gemini conversations with native titles, run status, and native read sync."""
    brain_root = Path.home() / ".gemini" / "antigravity" / "brain"
    if not brain_root.exists():
        return []
    native_meta = _load_antigravity_native_metadata()

    candidates = sorted(
        brain_root.glob("*/.system_generated/logs/transcript.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:limit]
    results: list[dict[str, Any]] = []
    for path in candidates:
        try:
            info = inspect_antigravity_transcript(path)
        except Exception:
            continue
        cid = info["conversation_id"]
        nmeta = native_meta.get(cid)
        if nmeta:
            if nmeta.get("title"):
                info["title"] = nmeta["title"]
            else:
                info["title"] = info["title_preview"]
            # Authoritative running state from Antigravity's conversation_summaries.db!
            # IMPORTANT: While an `ask_question` modal is open, Antigravity's DB still reports
            # CASCADE_RUN_STATUS_RUNNING — NEVER overwrite `waiting_for_user` with `responding`!
            ag_status = nmeta.get("status", "")
            if ag_status == "CASCADE_RUN_STATUS_RUNNING":
                if info["state"] != "waiting_for_user":
                    info["state"] = "responding"
                    info["state_label"] = STATUS_LABELS_ZH["responding"]
            elif ag_status == "CASCADE_RUN_STATUS_IDLE" and info["state"] == "responding":
                info["state"] = "completed"
                info["state_label"] = STATUS_LABELS_ZH["completed"]
                info["current_activity"] = "本轮回复已完成"

            # Native exact unread dot sync: compare last_modified vs last_user_view_time!
            last_view = nmeta.get("last_user_view_epoch")
            last_mod = max(float(nmeta.get("last_modified_epoch") or 0.0), float(info.get("updated_epoch") or 0.0))
            if info["state"] in ("responding", "waiting_for_user"):
                info["native_unread"] = False
            elif last_view is not None:
                info["native_unread"] = last_mod > (last_view + 3.0)
            else:
                info["native_unread"] = False
        else:
            info["title"] = info["title_preview"]
            info["native_unread"] = False
        results.append(info)
    return results


def _annotate_sessions_with_collab_and_viewed(
    agy_sessions: list[dict[str, Any]],
    codex_sessions: list[dict[str, Any]],
    projects: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Attach `unviewed_completed`, `is_collaborative` (P0), and detect same-name/shared-folder pairs."""
    viewed_state = load_viewed_state()
    pins = load_collab_pins()
    pinned_keys = set(pins.get("session_keys") or [])

    # 1. Collect formal GC-ARIS shared-folder projects
    collab_codex_ids: set[str] = set()
    collab_agy_map: dict[str, dict[str, Any]] = {}
    collab_codex_map: dict[str, dict[str, Any]] = {}
    collab_project_names: set[str] = set()
    collab_folders: set[str] = set()
    for p in projects:
        pr = p["project"]
        slug = pr["slug"]
        title = pr.get("display_title") or pr["title"]
        paper_title = pr.get("paper_title") or title
        shared_dir = pr.get("shared_folder") or str(PROJECTS_DIR / slug)
        collab_project_names.add(slug.lower())
        if len(title.strip()) >= 2:
            collab_project_names.add(title.strip().lower())
        if len(paper_title.strip()) >= 2:
            collab_project_names.add(paper_title.strip().lower())
        collab_folders.add(_normalize_path_str(shared_dir))
        if pr.get("antigravity_conversation_id"):
            collab_agy_map[str(pr["antigravity_conversation_id"])] = pr
        for sid in (p.get("associated_sessions") or []):
            if sid.get("session_id"):
                sval = str(sid["session_id"])
                collab_codex_ids.add(sval)
                collab_codex_map[sval] = pr
        for k_s, v_s in (pr.get("codex_sessions") or {}).items():
            if isinstance(v_s, str) and v_s and k_s not in ("controller", "link_check"):
                collab_codex_ids.add(v_s)
                collab_codex_map[v_s] = pr

    from .master_control import get_master_session_ids

    master_cid, master_codex_id = get_master_session_ids()

    # 2. Automatic cross-harness same-name / same-folder matching!
    # If a Codex folder name (excluding generic names like new-chat/NewProject/desktop) ALSO appears
    # in an Antigravity conversation title/content, pair them automatically as a P0 Collaborative Project!
    generic_names = {"new-chat", "newproject", "desktop", "documents", "users", "projects", "test", "tmp", "gemini-codex-aris"}
    codex_by_folder_name: dict[str, list[dict[str, Any]]] = {}
    for s in codex_sessions:
        if master_codex_id and s.get("session_id") == master_codex_id:
            continue
        pname = str(s.get("project_name") or "").strip()
        pl = pname.lower()
        if len(pname) >= 2 and pl not in generic_names:
            codex_by_folder_name.setdefault(pl, []).append(s)

    same_name_matches: dict[str, dict[str, Any]] = {}
    for agy_s in agy_sessions:
        if agy_s.get("conversation_id") == master_cid:
            continue
        agy_blob = f"{agy_s.get('title_preview', '')} {agy_s.get('last_message_preview', '')}".lower()
        for folder_l, cx_list in codex_by_folder_name.items():
            if folder_l in agy_blob:
                rep_cx = cx_list[0]
                grp = same_name_matches.setdefault(
                    folder_l,
                    {
                        "name": rep_cx.get("project_name") or folder_l,
                        "shared_folder": rep_cx.get("cwd") or "",
                        "antigravity_sessions": [],
                        "codex_sessions": cx_list,
                    },
                )
                grp["antigravity_sessions"].append(agy_s)

    matched_agy_keys = {
        s["item_key"] for g in same_name_matches.values() for s in g["antigravity_sessions"]
    }
    matched_cx_keys = {
        s["item_key"] for g in same_name_matches.values() for s in g["codex_sessions"]
    }

    collab_pairs: list[dict[str, Any]] = []

    for s in agy_sessions:
        key = s["item_key"]
        # Use native Antigravity read state as ground truth (cleared automatically when viewed in Antigravity!)
        if "native_unread" in s:
            s["unviewed_completed"] = bool(s["native_unread"])
        else:
            s["unviewed_completed"] = is_item_unviewed_completed(
                kind="session",
                item_id=key,
                state=s.get("state", "idle"),
                updated_epoch=float(s.get("updated_epoch", 0.0)),
                viewed_state=viewed_state,
            )
        title_str = str(s.get("title") or s.get("title_preview") or "")
        is_master = (s.get("conversation_id") == master_cid) or ("总控" in title_str and "虚空监视者" in title_str)
        s["is_master_control"] = is_master

        linked_proj = collab_agy_map.get(str(s.get("conversation_id") or ""))
        if linked_proj and not is_master:
            if linked_proj.get("display_title"):
                s["title"] = linked_proj["display_title"]
            if linked_proj.get("project_code"):
                s["project_code"] = linked_proj["project_code"]

        txt = f"{s.get('title') or title_str} {s.get('last_message_preview', '')}".lower()
        matched_project = (linked_proj.get("display_title") if linked_proj else None) or next(
            (nm for nm in collab_project_names if nm and nm in txt), None
        )
        # Master controller itself is shown in Project #01 Dual Master Hub, not generic paper collab pairs
        is_collab = (not is_master) and (
            key in pinned_keys
            or key in matched_agy_keys
            or bool(matched_project)
        )
        s["is_collaborative"] = is_collab
        s["collab_project_name"] = matched_project or (
            next((g["name"] for g in same_name_matches.values() if any(x["item_key"] == key for x in g["antigravity_sessions"])), None)
        ) if is_collab else None
        s["priority"] = "P0" if is_collab else ("CTRL" if is_master else "P1")

    for s in codex_sessions:
        key = s["item_key"]
        # Use native Codex Desktop read state as ground truth (cleared automatically when clicked in Codex!)
        if "native_unread" in s:
            s["unviewed_completed"] = bool(s["native_unread"])
        else:
            s["unviewed_completed"] = is_item_unviewed_completed(
                kind="session",
                item_id=key,
                state=s.get("state", "idle"),
                updated_epoch=float(s.get("updated_epoch", 0.0)),
                viewed_state=viewed_state,
            )
        is_master = bool(master_codex_id and s.get("session_id") == master_codex_id)
        if is_master:
            s["title"] = "虚空监视者 · GPT 总控"
            s["project_name"] = "系统总控"
        else:
            linked_pr = collab_codex_map.get(str(s.get("session_id") or ""))
            if linked_pr:
                if linked_pr.get("display_title"):
                    s["title"] = linked_pr["display_title"]
                if linked_pr.get("project_code"):
                    s["project_name"] = f"项目 {linked_pr['project_code']}"
                    s["project_code"] = linked_pr["project_code"]
        norm_cwd = _normalize_path_str(s.get("cwd"))
        in_collab_folder = any(
            cf and norm_cwd and (norm_cwd == cf or norm_cwd.startswith(cf + os.sep))
            for cf in collab_folders
        )
        is_collab = (not is_master) and (
            key in pinned_keys
            or key in matched_cx_keys
            or in_collab_folder
            or s.get("session_id") in collab_codex_ids
        )
        s["is_master_control"] = is_master
        s["is_collaborative"] = is_collab
        s["collab_project_name"] = s.get("project_name") if is_collab else None
        s["priority"] = "P0" if is_collab else ("CTRL" if is_master else "P1")

    # Build unified P0 cross-harness same-name paired summaries
    for folder_l, g in same_name_matches.items():
        agy_top = g["antigravity_sessions"][0]
        cx_top = g["codex_sessions"][0]
        collab_pairs.append(
            {
                "kind": "same_name_pair",
                "name": g["name"],
                "shared_folder": g["shared_folder"],
                "antigravity_state": agy_top.get("state"),
                "antigravity_label": agy_top.get("state_label"),
                "antigravity_activity": agy_top.get("current_activity"),
                "antigravity_key": agy_top.get("item_key"),
                "codex_state": cx_top.get("state"),
                "codex_label": cx_top.get("state_label"),
                "codex_activity": cx_top.get("current_activity"),
                "codex_key": cx_top.get("item_key"),
                "codex_count": len(g["codex_sessions"]),
                "unviewed_completed": bool(agy_top.get("unviewed_completed") or cx_top.get("unviewed_completed")),
                "updated_at": max(str(agy_top.get("updated_at") or ""), str(cx_top.get("updated_at") or "")),
            }
        )

    # Also attach any manually pinned sessions not already in a pair
    for s in agy_sessions + codex_sessions:
        if s["item_key"] in pinned_keys and s["item_key"] not in matched_agy_keys and s["item_key"] not in matched_cx_keys:
            collab_pairs.append(
                {
                    "kind": "pinned_session",
                    "name": s.get("project_name") or s.get("title_preview") or s["item_key"],
                    "shared_folder": s.get("cwd") or "",
                    "harness": "Antigravity / Gemini" if s.get("harness") == "antigravity" else "ChatGPT / Codex",
                    "item_key": s["item_key"],
                    "state": s.get("state"),
                    "state_label": s.get("state_label"),
                    "current_activity": s.get("current_activity"),
                    "unviewed_completed": bool(s.get("unviewed_completed")),
                    "updated_at": s.get("updated_at"),
                }
            )

    # Sort: Waiting for User Input (RED) FIRST, then Working/Responding (PURPLE), then P0 collab, then Unread (AMBER), then newest!
    def _sort_key(item: dict[str, Any]) -> tuple[int, int, int, int, float]:
        return (
            0 if item.get("state") == "waiting_for_user" else 1,
            0 if item.get("state") == "responding" else 1,
            0 if item.get("is_collaborative") else 1,
            0 if item.get("unviewed_completed") else 1,
            -float(item.get("updated_epoch", 0.0)),
        )

    agy_sessions.sort(key=_sort_key)
    codex_sessions.sort(key=_sort_key)
    return agy_sessions, codex_sessions, collab_pairs


def summarize_harness_state(sessions: list[dict[str, Any]], harness_name: str) -> dict[str, Any]:
    """Compute a top-level headline state + active/unviewed/collab counts for a harness."""
    if not sessions:
        return {
            "harness": harness_name,
            "state": "idle",
            "state_label": STATUS_LABELS_ZH["idle"],
            "active_count": 0,
            "waiting_count": 0,
            "unviewed_completed_count": 0,
            "collab_count": 0,
            "total_tracked": 0,
            "headline": "暂无活跃会话",
            "latest_session": None,
        }
    responding = [s for s in sessions if s.get("state") == "responding"]
    waiting = [s for s in sessions if s.get("state") == "waiting_for_user"]
    unviewed = [s for s in sessions if s.get("unviewed_completed")]
    collab = [s for s in sessions if s.get("is_collaborative")]
    errored = [s for s in sessions if s.get("state") in ("quota_exceeded", "failed") and (s.get("age_seconds", 9999) < 3600)]

    if responding:
        top = responding[0]
        st = "responding"
        headline = f"{len(responding)} 个进行中 · {top.get('current_activity', '')}"
    elif errored:
        top = errored[0]
        st = str(top.get("state"))
        headline = top.get("current_activity") or top.get("error_message") or "最近会话出现异常"
    elif waiting:
        top = waiting[0]
        st = "waiting_for_user"
        headline = f"{len(waiting)} 个等待你答复 · {top.get('current_activity', '')}"
    elif unviewed:
        top = unviewed[0]
        st = "completed"
        headline = f"{len(unviewed)} 个已完成未查看 · {top.get('current_activity', '')}"
    else:
        top = sessions[0]
        st = "completed"
        headline = f"全部已查看 · {top.get('current_activity', '')}"

    return {
        "harness": harness_name,
        "state": st,
        "state_label": STATUS_LABELS_ZH.get(st, st),
        "active_count": len(responding),
        "waiting_count": len(waiting),
        "unviewed_completed_count": len(unviewed),
        "collab_count": len(collab),
        "total_tracked": len(sessions),
        "headline": headline,
        "latest_session": top,
    }


def _extract_clean_paper_title(state: dict[str, Any]) -> str:
    """Return the clean academic paper title (stripping legacy controller/number prefixes)."""
    explicit = str(state.get("paper_title") or "").strip()
    if explicit:
        return explicit
    raw_title = str(state.get("title") or "").strip()
    cleaned = re.sub(r"^\d{1,3}\s*[·•\-]\s*(?:GC-ARIS\s*论文协作总控\s*[｜|]\s*)?", "", raw_title).strip()
    topic = str(state.get("topic") or "").strip()
    if topic and (not cleaned or len(cleaned) < 12 or "GC-ARIS" in cleaned):
        return topic
    return cleaned or str(state.get("slug") or "未命名论文项目")


def list_all_projects() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    viewed_state = load_viewed_state()
    candidate_dirs: list[Path] = []
    seen_norm: set[str] = set()

    for ext in list_registered_external_project_dirs():
        n = _normalize_path_str(str(ext))
        if n not in seen_norm:
            seen_norm.add(n)
            candidate_dirs.append(ext)

    if PROJECTS_DIR.exists():
        for child in sorted(PROJECTS_DIR.iterdir()):
            if child.is_dir():
                n = _normalize_path_str(str(child))
                if n not in seen_norm:
                    seen_norm.add(n)
                    candidate_dirs.append(child)

    # Collect formal collaborative paper/research projects (excluding system & paper master controllers)
    raw_entries: list[tuple[Path, dict[str, Any]]] = []
    for child in candidate_dirs:
        state_file = child / "00_meta" / "state.json"
        if not state_file.exists():
            continue
        try:
            state_raw = load_state(child)
            if state_raw.get("is_master_control") or state_raw.get("role") in ("system_master", "paper_master"):
                continue
            raw_entries.append((child, state_raw))
        except Exception:
            continue

    # Stable chronological 3-digit numbering: 001, 002, 003...
    raw_entries.sort(key=lambda pair: str(pair[1].get("created_at") or ""))
    used_codes: set[str] = set()
    next_seq = 1
    for child, state_raw in raw_entries:
        try:
            item = get_project_live_status(child)
            handoff = compute_project_handoff_state(child, state_raw, item["gpt_progress"])
            mtime = (child / "00_meta" / "state.json").stat().st_mtime
            live_file = child / "00_meta" / "live_status.json"
            if live_file.exists():
                mtime = max(mtime, live_file.stat().st_mtime)
            proj_state = item["gpt_progress"].get("state", "idle")
            if state_raw.get("current_stage") == "completed":
                proj_state = "completed"

            raw_code = str(state_raw.get("project_code") or "").strip()
            if raw_code.isdigit() and len(raw_code) == 3 and raw_code not in used_codes:
                code = raw_code
            else:
                while f"{next_seq:03d}" in used_codes:
                    next_seq += 1
                code = f"{next_seq:03d}"
                next_seq += 1
            used_codes.add(code)

            paper_title = _extract_clean_paper_title(state_raw)
            display_title = f"{code} · {paper_title}"

            item["priority"] = "P0"
            item["is_collaborative"] = True
            item["project"]["project_code"] = code
            item["project"]["paper_title"] = paper_title
            item["project"]["display_title"] = display_title
            item["project"]["title"] = display_title
            item["project"]["shared_folder"] = state_raw.get("shared_folder") or str(child)
            item["project"]["antigravity_conversation_id"] = state_raw.get("antigravity_conversation_id")
            item["project"]["codex_sessions"] = state_raw.get("codex_sessions") or {}
            item["project"]["schema_version"] = str(state_raw.get("schema_version") or "1.0")
            item["handoff"] = handoff
            item["progress"] = compute_project_progress(state_raw, item["gpt_progress"])
            item["v2"] = scan_project_v2_artifacts(child, state_raw)
            item["updated_epoch"] = mtime
            item["unviewed_completed"] = is_item_unviewed_completed(
                kind="project",
                item_id=state_raw["slug"],
                state=proj_state,
                updated_epoch=mtime,
                viewed_state=viewed_state,
            )
            results.append(item)
        except Exception:
            continue
    # Sort P0 projects: actively handing off / responding first, then ready for handoff, then unviewed, then newest
    results.sort(
        key=lambda x: (
            0 if x["handoff"]["handoff_status"] == "handing_off" else (
                1 if x["handoff"]["handoff_status"] in ("ready_for_codex", "awaiting_gemini", "ready_for_handoff") else 2
            ),
            0 if x.get("unviewed_completed") else 1,
            -float(x.get("updated_epoch", 0.0)),
        )
    )
    return results
