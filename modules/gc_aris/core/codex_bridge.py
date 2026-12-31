"""Local Codex CLI bridge with real-time streaming status, session resume, and JSON schema support."""

from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config_loader import discover_codex_executable, load_pipeline_config
from .monitor import STATUS_LABELS_ZH, _looks_like_waiting_for_user
from .process_io import ProcessIO
from .win_silent import hidden_subprocess_kwargs


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@dataclass
class CodexRunResult:
    ok: bool
    returncode: int
    session_id: str | None
    last_message_text: str
    parsed_json: dict[str, Any] | None
    jsonl_log_path: Path
    last_message_path: Path
    stderr: str
    error_message: str
    final_live_state: str
    command: list[str]


def _extract_error_from_jsonl(jsonl_path: Path) -> str:
    if not jsonl_path.exists():
        return ""
    errors: list[str] = []
    for raw_line in jsonl_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line.startswith("{"):
            continue
        try:
            evt = json.loads(line)
        except json.JSONDecodeError:
            continue
        evt_type = evt.get("type")
        if evt_type == "turn.failed" and isinstance(evt.get("error"), dict):
            msg = evt["error"].get("message")
            if isinstance(msg, str) and msg.strip():
                errors.append(msg.strip())
        elif evt_type == "error":
            msg = evt.get("message")
            if isinstance(msg, str) and msg.strip():
                errors.append(msg.strip())
    return errors[-1] if errors else ""


def _extract_session_id_from_jsonl(jsonl_path: Path) -> str | None:
    if not jsonl_path.exists():
        return None
    for raw_line in jsonl_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line.startswith("{"):
            continue
        try:
            evt = json.loads(line)
        except json.JSONDecodeError:
            continue
        for key in ("thread_id", "session_id", "conversation_id"):
            val = evt.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        payload = evt.get("payload")
        if isinstance(payload, dict):
            for key in ("thread_id", "session_id", "id"):
                val = payload.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
    return None


def _try_parse_json(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    if not stripped:
        return None
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 3 and lines[-1].strip().startswith("```"):
            stripped = "\n".join(lines[1:-1]).strip()
    try:
        obj = json.loads(stripped)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def _write_live_status(project_dir: Path, payload: dict[str, Any]) -> None:
    live_path = project_dir / "00_meta" / "live_status.json"
    live_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = live_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(live_path)


def _describe_stream_event(evt: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return (activity_description, optional_error_message) for a `codex exec --json` event."""
    et = evt.get("type", "")
    if et == "thread.started":
        return f"会话已建立 ({evt.get('thread_id', '')[:12]}...)", None
    if et == "turn.started":
        return "GPT 正在思考并规划执行步骤...", None
    if et == "turn.completed":
        return "本轮推理已完成，正在汇总产物...", None
    if et == "turn.failed":
        err = evt.get("error")
        msg = err.get("message") if isinstance(err, dict) else str(err)
        return f"执行失败: {str(msg)[:120]}", str(msg)
    if et == "error":
        msg = str(evt.get("message") or "未知错误")
        return f"错误: {msg[:120]}", msg
    if et in ("item.started", "item.updated", "item.completed"):
        item = evt.get("item")
        if isinstance(item, dict):
            itype = item.get("type", "")
            if itype == "reasoning":
                return "GPT 正在深度推理...", None
            if itype in ("command_execution", "shell_call"):
                cmd = str(item.get("command") or "")[:70]
                return f"正在运行命令: {cmd}" if cmd else "正在运行沙箱命令...", None
            if itype in ("file_change", "apply_patch"):
                return "正在读写项目实验/数据文件...", None
            if itype == "agent_message":
                txt = str(item.get("text") or "").strip()
                return f"正在输出回复 ({len(txt)} 字)...", None
            if itype == "error":
                msg = str(item.get("message") or "")
                if "ignoring" in msg.lower():
                    return None, None
                return f"警告: {msg[:100]}", None
    return None, None


def check_codex_health(explicit_exe: str | None = None) -> dict[str, Any]:
    pipeline = load_pipeline_config()
    exe_hint = explicit_exe or pipeline.get("codex", {}).get("executable", "")
    codex_exe = discover_codex_executable(exe_hint)
    if not codex_exe:
        return {
            "installed": False,
            "executable": None,
            "version": None,
            "login_status": "not_found",
        }

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    ver_proc = subprocess.run(
        [str(codex_exe), "--version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        env=env,
        **hidden_subprocess_kwargs(),
    )
    login_proc = subprocess.run(
        [str(codex_exe), "login", "status"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        env=env,
        **hidden_subprocess_kwargs(),
    )
    login_out = (login_proc.stdout + "\n" + login_proc.stderr).strip()
    return {
        "installed": True,
        "executable": str(codex_exe),
        "version": (ver_proc.stdout or ver_proc.stderr).strip(),
        "login_ok": login_proc.returncode == 0 or "Logged in" in login_out,
        "login_status": login_out,
    }


def run_codex_task(
    *,
    project_dir: Path,
    stage_key: str,
    prompt_text: str,
    sandbox: str = "workspace-write",
    schema_path: Path | None = None,
    model: str | None = None,
    resume_session_id: str | None = None,
    timeout_seconds: int | None = None,
    extra_config: list[str] | None = None,
) -> CodexRunResult:
    """Invoke local `codex exec` with live streaming JSONL status updates."""
    pipeline = load_pipeline_config()
    codex_cfg = pipeline.get("codex", {})
    codex_exe = discover_codex_executable(codex_cfg.get("executable", ""))
    if not codex_exe:
        raise FileNotFoundError(
            "Local codex executable not found. Install Codex CLI or set codex.executable in config/pipeline.yaml."
        )

    runs_dir = project_dir / "00_meta" / "codex_runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    jsonl_log_path = runs_dir / f"{stage_key}_{ts}.jsonl"
    last_message_path = runs_dir / f"{stage_key}_{ts}_last.txt"
    prompt_dump_path = runs_dir / f"{stage_key}_{ts}_prompt.md"
    prompt_dump_path.write_text(prompt_text, encoding="utf-8")

    selected_model = (
        model
        or codex_cfg.get("stage_models", {}).get(stage_key, "")
        or codex_cfg.get("default_model", "")
    )
    skip_git = bool(codex_cfg.get("skip_git_repo_check", True))
    timeout = timeout_seconds if timeout_seconds is not None else int(codex_cfg.get("timeout_seconds", 900))
    cfg_overrides = list(codex_cfg.get("extra_config", []) or [])
    if extra_config:
        cfg_overrides.extend(extra_config)

    if resume_session_id:
        cmd = [str(codex_exe), "exec", "resume"]
        if skip_git:
            cmd.append("--skip-git-repo-check")
        cmd.extend(["--json", "-o", str(last_message_path)])
        if schema_path:
            cmd.extend(["--output-schema", str(schema_path)])
        if selected_model:
            cmd.extend(["-m", selected_model])
        for item in cfg_overrides:
            cmd.extend(["-c", item])
        cmd.extend([resume_session_id, "-"])
    else:
        cmd = [str(codex_exe), "exec", "-C", str(project_dir), "-s", sandbox]
        if skip_git:
            cmd.append("--skip-git-repo-check")
        cmd.extend(["--json", "-o", str(last_message_path)])
        if schema_path:
            cmd.extend(["--output-schema", str(schema_path)])
        if selected_model:
            cmd.extend(["-m", selected_model])
        for item in cfg_overrides:
            cmd.extend(["-c", item])
        cmd.append("-")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    started_mono = time.monotonic()
    started_iso = _now_iso()
    recent_events: list[dict[str, str]] = [
        {"time": started_iso, "event": "spawn", "detail": f"已派发阶段 `{stage_key}` 给本机 Codex ({sandbox})"}
    ]
    live_state: dict[str, Any] = {
        "source": "gcaris_live_bridge",
        "state": "responding",
        "state_label": STATUS_LABELS_ZH["responding"],
        "stage_key": stage_key,
        "sandbox": sandbox,
        "session_id": resume_session_id,
        "pid": None,
        "started_at": started_iso,
        "updated_at": started_iso,
        "elapsed_seconds": 0.0,
        "current_activity": "正在启动 Codex 并加载任务上下文...",
        "last_message_preview": "",
        "error_message": None,
        "recent_events": recent_events,
    }
    _write_live_status(project_dir, live_state)

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(project_dir),
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        **hidden_subprocess_kwargs(),
    )
    error_message = ""
    session_id = resume_session_id
    pipes = ProcessIO(proc, prompt_text, timeout)
    try:
        with pipes, jsonl_log_path.open("w", encoding="utf-8") as log_fh:
            live_state["pid"] = proc.pid
            _write_live_status(project_dir, live_state)
            for raw_line in pipes.lines():
                log_fh.write(raw_line)
                log_fh.flush()
                elapsed = round(time.monotonic() - started_mono, 1)
                stripped = raw_line.strip()
                if not stripped.startswith("{"):
                    continue
                try:
                    evt = json.loads(stripped)
                except json.JSONDecodeError:
                    continue

                for key in ("thread_id", "session_id", "conversation_id"):
                    val = evt.get(key)
                    if isinstance(val, str) and val.strip():
                        session_id = val.strip()

                desc, err = _describe_stream_event(evt)
                if err:
                    error_message = err
                if desc:
                    now = _now_iso()
                    recent_events.append({"time": now, "event": str(evt.get("type", "event")), "detail": desc})
                    recent_events = recent_events[-12:]
                    live_state["session_id"] = session_id
                    live_state["elapsed_seconds"] = elapsed
                    live_state["updated_at"] = now
                    live_state["current_activity"] = desc
                    live_state["recent_events"] = recent_events
                    if error_message:
                        live_state["error_message"] = error_message
                    _write_live_status(project_dir, live_state)
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        returncode = -1
        error_message = f"任务超时（超过 {timeout} 秒）"

    stderr_text = pipes.stderr
    if stderr_text:
        (runs_dir / f"{stage_key}_{ts}.stderr.log").write_text(stderr_text, encoding="utf-8")

    last_msg = ""
    if last_message_path.exists():
        last_msg = last_message_path.read_text(encoding="utf-8", errors="replace").strip()

    session_id = session_id or _extract_session_id_from_jsonl(jsonl_log_path)
    error_message = error_message or _extract_error_from_jsonl(jsonl_log_path)
    parsed_json = _try_parse_json(last_msg)

    ok = (returncode == 0 and bool(last_msg))
    if not ok:
        final_state = "quota_exceeded" if "usage limit" in error_message.lower() else "failed"
        final_activity = error_message or f"Codex 退出异常 (exit={returncode})"
    else:
        status_field = (parsed_json or {}).get("status") if isinstance(parsed_json, dict) else None
        if status_field in ("blocked", "partial") or _looks_like_waiting_for_user(last_msg):
            final_state = "waiting_for_user"
            final_activity = (
                f"GPT 返回状态 `{status_field}`，需要你补充信息或答复后继续"
                if status_field in ("blocked", "partial")
                else "GPT 已完成回复并正在等待你的答复/确认"
            )
        else:
            final_state = "completed"
            final_activity = f"阶段 `{stage_key}` 已顺利完成"

    finished_iso = _now_iso()
    recent_events.append({"time": finished_iso, "event": final_state, "detail": final_activity})
    live_state.update(
        {
            "state": final_state,
            "state_label": STATUS_LABELS_ZH.get(final_state, final_state),
            "session_id": session_id,
            "elapsed_seconds": round(time.monotonic() - started_mono, 1),
            "updated_at": finished_iso,
            "finished_at": finished_iso,
            "current_activity": final_activity,
            "last_message_preview": last_msg[:300],
            "error_message": error_message or None,
            "recent_events": recent_events[-12:],
        }
    )
    _write_live_status(project_dir, live_state)

    # Auto-sync Codex Desktop thread display title to `001 · <paper_title>` via official app-server RPC
    if session_id:
        try:
            st_path = project_dir / "00_meta" / "state.json"
            if st_path.exists():
                st_data = json.loads(st_path.read_text(encoding="utf-8"))
                code = str(st_data.get("project_code") or "").strip()
                ptitle = str(st_data.get("paper_title") or st_data.get("title") or "").strip()
                if ptitle:
                    disp = ptitle if (code and ptitle.startswith(f"{code} ")) else (f"{code} · {ptitle}" if code else ptitle)
                    sync_codex_thread_name(codex_exe, session_id, disp)
        except Exception:
            pass

    return CodexRunResult(
        ok=ok,
        returncode=returncode,
        session_id=session_id,
        last_message_text=last_msg,
        parsed_json=parsed_json,
        jsonl_log_path=jsonl_log_path,
        last_message_path=last_message_path,
        stderr=stderr_text,
        error_message=error_message,
        final_live_state=final_state,
        command=cmd,
    )


def sync_codex_thread_name(codex_exe: Path, thread_id: str, name: str, timeout: float = 6.0) -> bool:
    """Silently set a Codex Desktop thread's display title via documented `codex app-server` RPC."""
    if not thread_id or not name:
        return False
    proc = subprocess.Popen(
        [str(codex_exe), "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        **hidden_subprocess_kwargs(),
    )
    try:
        if not proc.stdin or not proc.stdout:
            return False
        for msg in (
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "void-watcher", "version": "1.0.0"}, "capabilities": {"experimentalApi": True}}},
            {"jsonrpc": "2.0", "method": "initialized", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "thread/name/set", "params": {"threadId": thread_id, "name": name}},
        ):
            proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        proc.stdin.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            line = proc.stdout.readline()
            if not line:
                break
            if line.strip().startswith("{"):
                obj = json.loads(line)
                if obj.get("id") == 2:
                    return "error" not in obj
        return False
    except Exception:
        return False
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=1.5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
