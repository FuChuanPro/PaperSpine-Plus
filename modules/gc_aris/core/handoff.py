"""Persistent viewed-state ledger, P0 collaborative project tagging, and real-time handoff engine."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config_loader import ROOT_DIR
from .state_manager import (
    STAGE_DIRS, append_timeline, empty_review_summary, is_v2, load_state,
    new_data_round, new_parallel_track, project_dir_for, repeat_stage_round, stage_round,
)
from .win_silent import hidden_subprocess_kwargs

RUNTIME_DIR = ROOT_DIR / ".runtime"
VIEWED_STATE_PATH = RUNTIME_DIR / "viewed_state.json"
COLLAB_PINS_PATH = RUNTIME_DIR / "collab_pins.json"

_LOCK = threading.Lock()
_ACTIVE_HANDOFF_THREADS: dict[str, dict[str, Any]] = {}

STAGE_ORDER = [
    "01_proposal",
    "02_data",
    "03_draft",
    "04_experiments",
    "05_conclusion",
    "06_review",
]
STAGE_ORDER_V2 = list(STAGE_DIRS)

STAGE_META = {
    "01_proposal": {"name": "方案设计", "owner": "gemini", "codex_key": None},
    "01b_journal_anchor": {"name": "目标期刊锚定", "owner": "gemini", "codex_key": None},
    "02_data": {"name": "双源数据收集", "owner": "dual", "codex_key": "data_codex"},
    "03_draft": {"name": "论文初稿", "owner": "gemini", "codex_key": None},
    "04_experiments": {"name": "实验执行", "owner": "codex", "codex_key": "experiments"},
    "05_conclusion": {"name": "结论整合", "owner": "gemini", "codex_key": None},
    "06_review": {"name": "对抗评审", "owner": "codex", "codex_key": "review"},
    "06a_first_review": {"name": "严谨性初审", "owner": "codex", "codex_key": "first_review"},
    "06b_second_review": {"name": "并行编辑二审与共识", "owner": "dual", "codex_key": "second_review_codex"},
    "completed": {"name": "后续维护阶段", "owner": "dual", "codex_key": None},
    "maintenance": {"name": "后续维护阶段", "owner": "dual", "codex_key": None},
}
CODEX_STAGES = {meta["codex_key"]: sid for sid, meta in STAGE_META.items() if meta["codex_key"]}
GEMINI_STAGES = {
    **{sid: sid for sid, meta in STAGE_META.items() if meta["owner"] == "gemini"},
    "data_gemini": "02_data", "second_review_gemini": "06b_second_review",
}


def compute_project_progress(
    state: dict[str, Any],
    gpt_progress: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute N-step progress bar + lifecycle phase ('in_progress' vs 'maintenance')."""
    custom_steps = state.get("pipeline_steps")
    stages_map = state.get("stages") or {}
    cur_stage = str(state.get("current_stage") or "01_proposal")
    explicit_phase = str(state.get("lifecycle_phase") or "")
    is_running_now = bool(gpt_progress and gpt_progress.get("state") == "responding")

    steps: list[dict[str, Any]] = []
    if isinstance(custom_steps, list) and custom_steps:
        for idx, raw in enumerate(custom_steps, start=1):
            st = str(raw.get("status") or "pending")
            key = str(raw.get("key") or f"step_{idx:02d}")
            owner = str(raw.get("owner") or "dual")
            steps.append(
                {
                    "index": idx,
                    "key": key,
                    "name": str(raw.get("name") or key),
                    "owner": owner,
                    "status": st,
                }
            )
    else:
        order = STAGE_ORDER_V2 if is_v2(state) else STAGE_ORDER
        for idx, sid in enumerate(order, start=1):
            s_info = stages_map.get(sid) or {}
            meta = STAGE_META.get(sid, {"name": sid, "owner": "gemini"})
            raw_status = str(s_info.get("status") or "pending").lower()
            if raw_status in ("done", "completed"):
                st = "done"
            elif cur_stage == sid:
                st = "needs_revision" if raw_status == "needs_revision" else "active"
            else:
                st = raw_status if raw_status in ("done", "completed", "needs_revision") else "pending"
            steps.append(
                {
                    "index": idx,
                    "key": sid,
                    "name": str(s_info.get("name") or meta["name"]),
                    "owner": str(s_info.get("owner") or meta["owner"]),
                    "status": st,
                }
            )

    total_steps = len(steps)
    completed_steps = sum(1 for s in steps if s["status"] == "done")
    remaining_steps = max(0, total_steps - completed_steps)

    all_done = total_steps > 0 and completed_steps >= total_steps
    is_maintenance = all_done or cur_stage in ("completed", "maintenance") or explicit_phase == "maintenance"

    if is_maintenance:
        # Ensure all core steps display as done when explicitly in maintenance
        for s in steps:
            if s["status"] != "done":
                s["status"] = "done"
        completed_steps = total_steps
        remaining_steps = 0
        percent = 100
        active_step = None
        lifecycle_phase = "maintenance"
        lifecycle_label = "后续维护阶段"
        maint_note = str(
            state.get("maintenance_note")
            or f"全部 {total_steps} 个核心阶段已完成，项目正在后续维护与持续迭代阶段"
        )
        summary_text = f"全部 {total_steps}/{total_steps} 步已完成 · 项目正在后续维护阶段"
    else:
        active_step = None
        if is_v2(state) and not custom_steps:
            active_step = next((s for s in steps if s["key"] == cur_stage and s["status"] != "done"), None)
        if active_step is None:
            active_step = next((s for s in steps if s["status"] in ("active", "in_progress", "needs_revision")), None)
        if active_step is None:
            active_step = next((s for s in steps if s["status"] != "done"), None)
            if active_step is not None:
                active_step["status"] = "active"
        # Fractional visual progress when currently executing an active step
        frac = 0.4 if (active_step and is_running_now) else (0.15 if active_step else 0.0)
        percent = min(99, max(0, int(round(((completed_steps + frac) / max(1, total_steps)) * 100))))
        lifecycle_phase = "in_progress"
        lifecycle_label = "进行中"
        maint_note = ""
        if active_step:
            summary_text = (
                f"进行中 · 当前第 {active_step['index']}/{total_steps} 步「{active_step['name']}」"
                f" · 已完成 {completed_steps} 步，剩余 {remaining_steps} 步"
            )
        else:
            summary_text = f"进行中 · 已完成 {completed_steps}/{total_steps} 步，剩余 {remaining_steps} 步"

    status_zh = {
        "done": "已完成",
        "active": "进行中",
        "in_progress": "进行中",
        "needs_revision": "待修订",
        "pending": "剩余待做",
    }
    for s in steps:
        s["status_label"] = status_zh.get(s["status"], s["status"])

    return {
        "lifecycle_phase": lifecycle_phase,
        "lifecycle_label": lifecycle_label,
        "total_steps": total_steps,
        "completed_steps": completed_steps,
        "remaining_steps": remaining_steps,
        "percent": percent,
        "current_step_index": active_step["index"] if active_step else total_steps,
        "current_step_key": active_step["key"] if active_step else "maintenance",
        "current_step_name": active_step["name"] if active_step else "后续维护阶段",
        "summary_text": summary_text,
        "maintenance_active": is_maintenance,
        "maintenance_note": maint_note,
        "steps": steps,
    }


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return json.loads(json.dumps(default))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else json.loads(json.dumps(default))
    except Exception:
        return json.loads(json.dumps(default))



_ROUND_TAG = re.compile(r"(?:^|[_.-])(?:r|round[_-]?)(\d+)(?=[_.-]|$)", re.I)
_CARD = re.compile(r"journal.*(?:target|card|spec|anchor|guideline)|期刊.*(?:规范|卡|锚定)", re.I)
_CONSENSUS = re.compile(r"consensus|共识|priority_matrix", re.I)
_PEER = re.compile(r"peer[_-]?review|cross[_-]?review|互评", re.I)
_BLUEPRINT = re.compile(
    r"仿真|模拟数据|人工(?:数据)?采集|手工采集|用户(?:本人|自行)?(?:采集|收集)|"
    r"\bsimulat(?:ion|ed)\b|manual (?:data )?collection|详细数据要求|理想化数据趋向", re.I
)


def mentions_blueprint(text: str) -> bool:
    text = re.sub(r"(?:不涉及|未涉及|无需|不需要|不含|没有|不使用|未使用|无)\s*"
                  r"(?:仿真|模拟数据|人工采集|用户采集)(?:[、或/与及和]*(?:仿真|模拟数据|人工采集))*", "", text)
    return bool(_BLUEPRINT.search(text))


def _files(folder: Path, number: int | None = None, *, untagged: bool = True) -> list[Path]:
    """Only immediate, real artifacts. Never pick up Excel locks or a different round."""
    if not folder.is_dir() or folder.is_symlink():
        return []
    paths = []
    for path in folder.iterdir():
        if (path.name.startswith((".", "~", "#")) or path.suffix.lower() not in (".md", ".xlsx", ".json")
                or path.is_symlink() or not path.is_file()):
            continue
        tag = _ROUND_TAG.search(path.stem)
        if number is not None and (int(tag[1]) != number if tag else not untagged):
            continue
        paths.append(path)
    return sorted(paths, key=lambda p: p.name.casefold())


def _pair(paths: list[Path], preferred: str = "", aliases: dict[str, str] | None = None) -> dict[str, str]:
    """Group siblings by stem; an unrelated sheet cannot complete a Markdown report."""
    groups = {}
    for path in paths:
        ext = path.suffix[1:].lower()
        if ext not in ("md", "xlsx"):
            continue
        stem = path.stem.casefold()
        key = (aliases or {}).get(stem, stem)
        grp = groups.setdefault((path.parent, key), {"md": "", "xlsx": ""})
        grp[ext] = str(path.resolve())
    if not groups:
        return {"md": "", "xlsx": ""}
    return max(groups.items(), key=lambda item: (
        item[0][1] == preferred, all(item[1].values()), "report" in item[0][1] or "报告" in item[0][1],
        bool(item[1]["md"]),
    ))[1]


# These three pairs deliberately use different stems in the stage deliverables.
_STAGE_PAIRS = {
    "01_proposal": ("proposal", {"proposal_summary": "proposal"}),
    "01b_journal_anchor": ("journal_targets", {}),
    "03_draft": ("draft_current", {"draft_summary": "draft_current"}),
    "04_experiments": ("experiment_report", {}),
    "05_conclusion": ("conclusion_summary", {"manuscript_check": "conclusion_summary"}),
}


def stage_report(folder: Path, stage_id: str, number: int) -> dict[str, str]:
    preferred, aliases = _STAGE_PAIRS[stage_id]
    paths = _files(folder / f"round_{number}", number)
    if not paths:
        paths = _files(folder, number)
        if number > 1:
            # Fixed filenames stay available to downstream stages. A copy left
            # over from the preceding run is not a deliverable for this one.
            prior = folder.parent / "00_meta" / "round_history" / stage_id / f"round_{number - 1}"
            if prior.is_dir():
                paths = [p for p in paths if not _same_snapshot(p, prior / p.name)]
    if stage_id == "01b_journal_anchor":
        paths = [p for p in paths if _CARD.search(p.stem)]
    else:
        paths = [p for p in paths if p.stem not in ("experiment_protocol", "data_requirements", "manuscript_current")]
    return _pair(paths, preferred, aliases)


def _same_snapshot(path: Path, archived: Path) -> bool:
    try:
        a, b = path.stat(), archived.stat()
        return (a.st_size, a.st_mtime_ns) == (b.st_size, b.st_mtime_ns)
    except OSError:
        return False


def _complete(status: Any) -> bool:
    return status in ("done", "completed")


def _infer_status(record: dict, field: str, evidence: bool) -> None:
    if evidence and record.get(field) in (None, "", "pending"):
        record[field] = "done"


def _read_report(path: str) -> str:
    if not path:
        return ""
    try:
        return Path(path).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _scan_data(project: Path, state: dict, number: int) -> dict[str, Any]:
    root = project / "02_data" / f"round_{number}"
    saved = (state.get("data_rounds") or {}).get(str(number)) or {}
    row = {**new_data_round(), **saved, "round": number}
    track = (state.get("parallel_tracks") or {}).get("02_data") or {}
    if track.get("round", state.get("data_round", 1)) == number:
        for key in ("gemini_status", "codex_status", "peer_review_status", "merge_status"):
            if track.get(key) not in (None, "", "pending"):
                row[key] = track[key]
    row.setdefault("merge_status", "pending")
    merged = _files(root / "merged", number)
    local = _files(root, number)
    reports = [p for p in merged + local if not _PEER.search(p.stem)]
    row["reports"] = _pair(reports, f"data_round_{number}_report")
    def peer_evidence(path):
        if not _PEER.search(path.stem):
            return False
        if path.suffix.lower() == ".json":
            return _complete(_load_json(path, {}).get("status"))
        return True

    peer_files = [p for p in merged + local if peer_evidence(p)]
    peer_count = 0
    for engine in ("gemini", "codex"):
        batch = _files(root / f"{engine}_batch", number)
        peer_count += any(peer_evidence(p) for p in batch)
        outputs = [p for p in batch if not _PEER.search(p.stem)]
        row[engine + "_reports"] = _pair(outputs, f"{engine}_round_{number}_report")
        field = engine + "_status"
        result = next((p for p in outputs if p.name == "codex_data_report.json"), None)
        payload = _load_json(result, {}) if result else {}
        status = payload.get("status")
        if status in ("blocked", "partial", "failed", "in_progress"):
            row[field] = status
        elif result and not payload:
            row[field] = "in_progress"
        else:
            _infer_status(row, field, bool(outputs))
            if row[field] == "pending" and any(p.is_file() and not p.name.startswith((".", "~"))
                                              for p in (root / f"{engine}_batch").glob("*")):
                row[field] = "in_progress"
    md = _read_report(row["reports"]["md"])
    peer_done = any(_PEER.search(line) and not re.search(r"待|未|暂缺|pending|not yet", line, re.I)
                    for line in md.splitlines())
    _infer_status(row, "peer_review_status", bool(peer_files) or peer_count == 2 or peer_done)
    _infer_status(row, "merge_status", all(row["reports"].values()))
    row["has_simulation_or_manual_blueprint"] = bool(
        saved.get("has_simulation_or_manual_blueprint") or mentions_blueprint(md)
        or any(mentions_blueprint(_read_report(row[k + "_reports"]["md"])) for k in ("gemini", "codex"))
    )
    return row


def review_files(project: Path, stage_id: str, number: int) -> list[Path]:
    folder = project / STAGE_DIRS[stage_id]
    files = _files(folder, number, untagged=number == 1) + _files(folder / f"round_{number}", number)
    # Early v2 drafts used 06_review/first_review_rigor_rN directly.
    if stage_id == "06a_first_review":
        files.extend(p for p in _files(folder.parent, number) if p.stem.startswith("first_review_rigor"))
    return files


def _score(n: Any) -> bool:
    return type(n) in (int, float) and 0 <= n <= 10


def _summarize_reviews(state: dict, first: list[Path], second: list[Path]) -> dict[str, Any]:
    summary = empty_review_summary()
    cached = state.get("review_summary") or {}
    for key in summary:
        if key in cached and (not key.endswith("_score") or _score(cached[key])):
            summary[key] = cached[key]
    for path in first:
        if path.suffix.lower() == ".json":
            score = _load_json(path, {}).get("rigor_score")
            if _score(score):
                summary["first_review_rigor_score"] = score
                break
    decisions = [(_CONSENSUS.search(p.stem), _load_json(p, {})) for p in second if p.suffix.lower() == ".json"]
    # A signed-off consensus takes precedence. Otherwise show the mean of available editor scores.
    for field, dest in (("editorial_acceptance_potential", "second_review_editorial_score"),
                        ("innovation_edge_score", "innovation_edge_score")):
        scores = [d[field] for consensus, d in decisions if consensus and _score(d.get(field))]
        if not scores:
            scores = [d[field] for _, d in decisions if _score(d.get(field))]
        if scores:
            summary[dest] = round(sum(scores) / len(scores), 2)
    notes = str(summary["anti_defensiveness_notes"] or "").split("；") if summary["anti_defensiveness_notes"] else []
    for _, decision in decisions:
        check = decision.get("anti_defensiveness_check")
        if isinstance(check, dict):
            if check.get("overly_defensive") is True:
                summary["anti_defensiveness_warning"] = True
            if isinstance(check.get("warnings"), list):
                notes.extend(s for s in check["warnings"] if isinstance(s, str) and s.strip())
    summary["anti_defensiveness_notes"] = "；".join(dict.fromkeys(map(str, notes)))
    return summary


def scan_project_v2_artifacts(project_dir: Path, state: dict[str, Any]) -> dict[str, Any]:
    """Read-only dashboard projection. Status and paths are scoped to a single stage round."""
    project = Path(project_dir).resolve()
    targets = [dict(j) for j in state.get("journal_targets") or [] if isinstance(j, dict)]
    active = state.get("active_journal") or next((j.get("name") for j in targets if j.get("active")), None)
    if isinstance(active, dict):
        active = active.get("name")
    if not isinstance(active, str) or not active.strip():
        active = None
    reports = {sid: stage_report(project / STAGE_DIRS[sid], sid, stage_round(state, sid))
               for sid in _STAGE_PAIRS}
    data_round = stage_round(state, "02_data")
    numbers = {data_round}
    numbers.update(int(s) for s in state.get("data_rounds") or {} if str(s).isdigit() and int(s) > 0)
    for folder in (project / "02_data").glob("round_*"):
        n = folder.name[6:]
        if n.isdigit() and int(n) and folder.is_dir() and not folder.is_symlink():
            numbers.add(int(n))
    history = [_scan_data(project, state, n) for n in sorted(numbers)]
    current = next(row for row in history if row["round"] == data_round)
    reports["02_data"] = current["reports"].copy()
    tracks = {}
    for sid in ("02_data", "06b_second_review"):
        number = stage_round(state, sid)
        track = new_parallel_track(sid, number)
        raw = (state.get("parallel_tracks") or {}).get(sid) or {}
        if raw.get("round", number) == number:
            track.update(raw)
        if sid == "02_data":
            track.update({key: current[key] for key in track if key.endswith("_status") and key in current})
        tracks[sid] = track

    first_round = stage_round(state, "06a_first_review")
    second_round = stage_round(state, "06b_second_review")
    first = review_files(project, "06a_first_review", first_round)
    second = review_files(project, "06b_second_review", second_round)
    reports["06a_first_review"] = _pair(first, f"first_review_rigor_r{first_round}")
    consensus = [p for p in second if _CONSENSUS.search(p.stem)]
    reports["06b_second_review"] = _pair(consensus or second, f"consensus_r{second_round}")
    editors = tracks["06b_second_review"]
    for engine in ("gemini", "codex"):
        own = [p for p in second if engine in p.stem.lower() or (engine == "codex" and "gpt" in p.stem.lower())]
        _infer_status(editors, engine + "_status",
                      any(p.suffix.lower() == ".md" or (p.suffix.lower() == ".json" and _load_json(p, {}))
                          for p in own))
    _infer_status(editors, "consensus_status", all(_pair(consensus).values()))

    return {
        "journal_targets": targets, "active_journal": active,
        "journal_card_files": reports["01b_journal_anchor"].copy(),
        "data_round": data_round, "data_rounds_history": history,
        "parallel_tracks": tracks, "reports_by_stage": reports,
        "has_simulation_or_manual_blueprint": current["has_simulation_or_manual_blueprint"],
        "review_summary": _summarize_reviews(state, first, second),
    }


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_viewed_state() -> dict[str, Any]:
    with _LOCK:
        if not VIEWED_STATE_PATH.exists():
            # Baseline: items completed >24h ago won't flood unviewed count on first boot
            initial = {
                "baseline_epoch": time.time() - 86400,
                "sessions": {},
                "projects": {},
            }
            _save_json(VIEWED_STATE_PATH, initial)
            return initial
        return _load_json(VIEWED_STATE_PATH, {"baseline_epoch": time.time() - 86400, "sessions": {}, "projects": {}})


def is_item_unviewed_completed(
    *,
    kind: str,
    item_id: str,
    state: str,
    updated_epoch: float,
    viewed_state: dict[str, Any] | None = None,
) -> bool:
    """Return True if an item finished/needs reply and has not been marked viewed since its latest update."""
    if state not in ("completed", "waiting_for_user"):
        return False
    vs = viewed_state or load_viewed_state()
    bucket = vs.get("projects" if kind == "project" else "sessions", {})
    rec = bucket.get(item_id)
    if isinstance(rec, dict) and isinstance(rec.get("viewed_at"), (int, float)):
        return updated_epoch > float(rec["viewed_at"]) + 1.0
    baseline = float(vs.get("baseline_epoch", 0.0))
    return updated_epoch >= baseline


def mark_viewed(kind: str, item_ids: list[str]) -> dict[str, Any]:
    now = time.time()
    with _LOCK:
        vs = _load_json(VIEWED_STATE_PATH, {"baseline_epoch": now - 86400, "sessions": {}, "projects": {}})
        bucket_key = "projects" if kind == "project" else "sessions"
        bucket = vs.setdefault(bucket_key, {})
        for item_id in item_ids:
            if item_id:
                bucket[str(item_id)] = {"viewed_at": now, "viewed_at_iso": _now_iso()}
        _save_json(VIEWED_STATE_PATH, vs)
    return {"ok": True, "marked_count": len(item_ids), "kind": kind}


def load_collab_pins() -> dict[str, Any]:
    with _LOCK:
        return _load_json(COLLAB_PINS_PATH, {"session_keys": [], "keywords": []})


def toggle_collab_pin(session_key: str, pinned: bool) -> dict[str, Any]:
    with _LOCK:
        data = _load_json(COLLAB_PINS_PATH, {"session_keys": [], "keywords": []})
        keys = set(data.get("session_keys") or [])
        if pinned:
            keys.add(session_key)
        else:
            keys.discard(session_key)
        data["session_keys"] = sorted(keys)
        _save_json(COLLAB_PINS_PATH, data)
    return {"ok": True, "session_key": session_key, "pinned": pinned}


def append_handoff_log(
    project_dir: Path,
    *,
    from_engine: str,
    to_engine: str,
    stage_id: str,
    action: str,
    detail: str,
    status: str = "dispatched",
) -> dict[str, Any]:
    log_path = project_dir / "00_meta" / "handoff_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "time": _now_iso(),
        "from_engine": from_engine,
        "to_engine": to_engine,
        "stage_id": stage_id,
        "action": action,
        "detail": detail,
        "status": status,
    }
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_handoff_log(project_dir: Path, limit: int = 12) -> list[dict[str, Any]]:
    log_path = project_dir / "00_meta" / "handoff_log.jsonl"
    if not log_path.exists():
        return []
    entries: list[dict[str, Any]] = []
    for raw in log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]:
        raw = raw.strip()
        if not raw.startswith("{"):
            continue
        try:
            entries.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return entries



def _dual_handoff(stage_id: str, track: dict[str, Any], running: bool) -> dict[str, Any]:
    data = stage_id == "02_data"
    task = "同题采集" if data else "编辑二审"
    codex = STAGE_META[stage_id]["codex_key"]
    gemini = "data_gemini" if data else "second_review_gemini"
    actions = []
    prefix = f"第 {track['round']} 轮 · "
    g_done, c_done = (_complete(track[k]) for k in ("gemini_status", "codex_status"))

    def action(engine, key, label):
        return {"target_engine": engine, "stage_id": stage_id, "stage_key": key, "button_label": label}

    if not (g_done and c_done):
        if not c_done and not running:
            actions.append(action("codex", codex, f"交接给 Codex 执行{task}"))
        if not g_done:
            actions.append(action("gemini", gemini, f"生成 Gemini {task}交接包"))
        status = "handing_off" if running else ("awaiting_gemini" if c_done else "ready_for_codex")
        label = f"{task} · Gemini {track['gemini_status']} / Codex {'执行中' if running else track['codex_status']}"
    elif data and not _complete(track["peer_review_status"]):
        status, label = "awaiting_peer_review", "两端已交卷，待双向逐项互评"
        actions.append(action("gemini", gemini, "交接 Gemini 互评"))
        if not running:
            actions.append(action("codex", codex, "交接 Codex 互评"))
    elif data and not _complete(track["merge_status"]):
        status, label = "awaiting_merge", "已互评，待择优汇总双报告"
        actions.append(action("gemini", gemini, "交接 Gemini 汇总"))
    elif not data and not _complete(track["consensus_status"]):
        status, label = "awaiting_consensus", "双方编辑意见已就绪，待汇总共识矩阵"
        actions.append(action("gemini", gemini, "交接 Gemini 汇总编辑共识"))
    else:
        status, label = "ready_for_handoff", "本轮已汇总，待用户决定是否加跑或推进"
    return {
        "handoff_status": status, "handoff_label": prefix + label,
        "handoff_arrow": f"Gemini ⇄ Codex · {task} · {label}",
        "next_action": actions[0] if actions else None, "parallel_actions": actions,
    }


def trigger_repeat_round(slug: str, stage_id: str, extra: str = "") -> dict[str, Any]:
    """Open a round and return the handoff choices without dispatching a paid task."""
    try:
        project = project_dir_for(slug)
        with _LOCK:
            if (_ACTIVE_HANDOFF_THREADS.get(slug) or {}).get("running"):
                return {"ok": False, "error": "Codex 仍在执行本项目，请在当前交接完成后加跑。"}
            state = repeat_stage_round(project, stage_id, extra)
            number = stage_round(state, stage_id)
            detail = f"{stage_id} 已开启第 {number} 轮。{extra.strip()}"
            log = append_handoff_log(
                project, from_engine="user", to_engine=STAGE_META[stage_id]["owner"],
                stage_id=stage_id, action="repeat-round", detail=detail, status="ready",
            )
        handoff = compute_project_handoff_state(project, state, {})
        return {
            "ok": True, "slug": slug, "stage_id": stage_id, "round": number,
            "data_round": state.get("data_round"), "revision": state["stages"][stage_id]["revision"],
            "parallel_tracks": handoff.get("parallel_tracks", {}), "message": detail,
            "handoff": handoff, "next_action": handoff["next_action"], "log": log,
        }
    except (ValueError, OSError, KeyError) as exc:
        return {"ok": False, "error": str(exc), "slug": slug, "stage_id": stage_id}


def compute_project_handoff_state(project_dir: Path, state: dict[str, Any], gpt_progress: dict[str, Any]) -> dict[str, Any]:
    """Compute real-time handoff direction, readiness, and executable next action for a P0 collab project."""
    slug = state["slug"]
    cur_stage = state.get("current_stage", "01_proposal")
    stages = state.get("stages") or {}
    meta = STAGE_META.get(cur_stage, {"name": cur_stage, "owner": "gemini", "codex_key": None})
    owner = meta["owner"]
    codex_key = meta["codex_key"]
    cur_stage_status = (stages.get(cur_stage) or {}).get("status", "pending")

    # Determine previous stage / sender
    prev_stage = None
    prev_owner = "user"
    v2 = is_v2(state)
    order = STAGE_ORDER_V2 if v2 else STAGE_ORDER
    if cur_stage in order:
        idx = order.index(cur_stage)
        if idx > 0:
            prev_stage = order[idx - 1]
            prev_owner = STAGE_META[prev_stage]["owner"]

    active_job = _ACTIVE_HANDOFF_THREADS.get(slug)
    is_dispatching = bool(active_job and active_job.get("running"))
    running = is_dispatching or gpt_progress.get("state") == "responding"
    common = {
        "priority": "P0", "is_collaborative": True, "current_stage": cur_stage,
        "current_stage_name": ((stages.get(cur_stage) or {}).get("name") if v2 else None) or meta["name"],
        "current_owner": owner,
        "active_dispatch": active_job if is_dispatching else None,
        "recent_handoffs": read_handoff_log(project_dir, limit=8),
    }

    if cur_stage in ("completed", "maintenance") or state.get("lifecycle_phase") == "maintenance":
        handoff_status = "maintenance"
        handoff_label = "全部阶段已完成 · 项目正在后续维护阶段"
        arrow = "Gemini ✦ × Codex ◎ ⇄ 后续维护与持续迭代"
        next_action = None
    elif v2 and cur_stage in ("02_data", "06b_second_review"):
        tracks = scan_project_v2_artifacts(project_dir, state)["parallel_tracks"]
        track = tracks[cur_stage]
        if running and not _complete(track["codex_status"]):
            track["codex_status"] = "in_progress"
        return {**common, "parallel_tracks": tracks, **_dual_handoff(cur_stage, track, running)}
    elif running:
        handoff_status = "handing_off"
        handoff_label = f"实时交接执行中 · Codex 正在处理 {meta['name']}"
        arrow = f"Gemini ━━▶ Codex ({cur_stage} · 执行中)"
        next_action = None
    elif v2 and _complete(cur_stage_status):
        handoff_status, handoff_label = "ready_for_handoff", f"「{meta['name']}」已完成，待确认推进"
        arrow, next_action = f"{cur_stage} ━━▶ 下一阶段", None
    elif owner == "codex":
        handoff_status = "ready_for_codex"
        handoff_label = f"就绪待交接 · 可立即交接给 Codex 执行「{meta['name']}」"
        arrow = f"Gemini ({prev_stage or '上游'}) ━━▶ Codex ({cur_stage} · {meta['name']})"
        next_action = {
            "target_engine": "codex",
            "stage_id": cur_stage,
            "stage_key": codex_key,
            "button_label": f"立即实时交接给 Codex ({meta['name']})",
        }
    elif owner == "dual":
        codex_done = (project_dir / "02_data" / "codex_sources" / "codex_data_report.json").exists()
        gemini_done = (project_dir / "02_data" / "gemini_sources" / "literature_notes.md").exists()
        if not codex_done:
            handoff_status = "ready_for_codex"
            handoff_label = "双源协同阶段 · 待交接给 Codex 执行脚本数据采集与体检"
            arrow = "Gemini + Codex ⇄ 02_data 双源协同"
            next_action = {
                "target_engine": "codex",
                "stage_id": "02_data",
                "stage_key": "data_codex",
                "button_label": "交接数据脚本任务给 Codex",
            }
        elif not gemini_done:
            handoff_status = "awaiting_gemini"
            handoff_label = "Codex 数据侧已完成 · 待交接给 Gemini 补全文献并合并数据底座"
            arrow = "Codex (data_codex) ━━▶ Gemini (文献汇总)"
            next_action = {
                "target_engine": "gemini",
                "stage_id": "02_data",
                "stage_key": "data_gemini",
                "button_label": "生成并复制交接包给 Gemini",
            }
        else:
            handoff_status = "awaiting_gemini"
            handoff_label = "双源数据已就绪 · 待 Gemini 汇总后进入初稿"
            arrow = "02_data ━━▶ Gemini (03_draft)"
            next_action = {
                "target_engine": "gemini",
                "stage_id": "02_data",
                "stage_key": "data_gemini",
                "button_label": "生成交接包给 Gemini",
            }
    else:
        # Owner is Gemini (01_proposal / 03_draft / 05_conclusion)
        if prev_owner == "codex" or state.get("latest_review_verdict"):
            handoff_status = "awaiting_gemini"
            handoff_label = f"Codex 已交卷 · 等待 Gemini 实时接棒「{meta['name']}」"
            arrow = f"Codex ({prev_stage or '06_review'}) ━━▶ Gemini ({cur_stage} · {meta['name']})"
        elif cur_stage_status == "done":
            handoff_status = "ready_for_handoff"
            handoff_label = f"Gemini 已完成「{meta['name']}」 · 待进入下一阶段"
            arrow = f"Gemini ({cur_stage}) ━━▶ 下一阶段"
        else:
            handoff_status = "awaiting_gemini"
            handoff_label = f"当前由 Gemini 主导「{meta['name']}」"
            arrow = f"Gemini ({cur_stage} · {meta['name']})"
        next_action = {
            "target_engine": "gemini",
            "stage_id": cur_stage,
            "stage_key": cur_stage,
            "button_label": f"生成交接包给 Gemini ({meta['name']})",
        }

    return {
        **common,
        "handoff_status": handoff_status,
        "handoff_label": handoff_label,
        "handoff_arrow": arrow,
        "next_action": next_action,
    }


def trigger_live_handoff(slug: str, stage_key: str | None = None, extra: str = "") -> dict[str, Any]:
    """Execute a real-time handoff for a collaborative project.

    - If target is a Codex stage, spawns a background
      `core/cli.py codex-run` worker with live streaming updates to `00_meta/live_status.json`.
    - If target is a Gemini stage: renders the full handoff packet to
      `00_meta/latest_handoff_for_gemini.md` and returns a ready-to-paste prompt for Antigravity.
    """
    proj_dir = project_dir_for(slug)
    state = load_state(proj_dir)
    cur_stage = state.get("current_stage", "01_proposal")
    meta = STAGE_META.get(cur_stage, {"name": cur_stage, "owner": "gemini", "codex_key": None})

    resolved_key = stage_key or meta.get("codex_key") or cur_stage
    packet = None
    if is_v2(state) and cur_stage in ("02_data", "06b_second_review"):
        view = compute_project_handoff_state(proj_dir, state, {})
        if not stage_key:
            if not view["next_action"]:
                return {"ok": False, "error": view["handoff_label"]}
            resolved_key = view["next_action"]["stage_key"]

    if resolved_key in CODEX_STAGES:
        with _LOCK:
            existing = _ACTIVE_HANDOFF_THREADS.get(slug)
            if existing and existing.get("running"):
                return {
                    "ok": False,
                    "error": f"项目 `{slug}` 已有正在执行中的 Codex 交接任务 ({existing.get('stage_key')})",
                }
            if is_v2(state) and cur_stage in ("02_data", "06b_second_review") and resolved_key == meta["codex_key"]:
                # Only publish the partner packet after duplicate dispatches have been ruled out.
                other = next((a for a in view.get("parallel_actions", []) if a["target_engine"] == "gemini"), None)
                if other and not _complete(view["parallel_tracks"][cur_stage]["gemini_status"]):
                    packet = _gemini_packet(proj_dir, state, other["stage_key"], extra)
            job_info: dict[str, Any] = {
                "slug": slug,
                "stage_key": resolved_key,
                "started_at": _now_iso(),
                "running": True,
                "returncode": None,
            }
            _ACTIVE_HANDOFF_THREADS[slug] = job_info

        append_handoff_log(
            proj_dir,
            from_engine="Gemini",
            to_engine="Codex",
            stage_id=cur_stage,
            action=f"codex-run:{resolved_key}",
            detail=f"实时交接给本机 Codex 执行 `{resolved_key}`",
            status="dispatched",
        )
        append_timeline(proj_dir, "handoff", cur_stage, f"通过监控台触发实时交接 -> Codex (`{resolved_key}`)")

        def _worker() -> None:
            cli_path = ROOT_DIR / "core" / "cli.py"
            cmd = [sys.executable, str(cli_path), "codex-run", slug, resolved_key]
            if extra.strip():
                cmd.extend(["--extra", extra.strip()])
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=str(ROOT_DIR),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                    **hidden_subprocess_kwargs(),
                )
                rc = proc.returncode
                append_handoff_log(
                    proj_dir,
                    from_engine="Codex",
                    to_engine="Gemini",
                    stage_id=cur_stage,
                    action=f"codex-done:{resolved_key}",
                    detail=f"Codex 执行结束 (exit={rc})，已准备交回 Gemini",
                    status="completed" if rc == 0 else "failed",
                )
            except Exception as exc:
                rc = -1
                append_handoff_log(
                    proj_dir,
                    from_engine="Codex",
                    to_engine="Gemini",
                    stage_id=cur_stage,
                    action=f"codex-error:{resolved_key}",
                    detail=str(exc),
                    status="failed",
                )
            finally:
                with _LOCK:
                    job_info["running"] = False
                    job_info["returncode"] = rc
                    job_info["finished_at"] = _now_iso()

        threading.Thread(target=_worker, name=f"handoff-{slug}", daemon=True).start()
        return {
            "ok": True,
            "target_engine": "codex",
            "slug": slug,
            "stage_key": resolved_key,
            **({"gemini_packet": packet, "copy_instruction": packet["copy_instruction"]} if packet else {}),
            "message": f"已实时交接给 Codex 后台执行 `{resolved_key}`，监控台将每 2 秒同步最新进展。",
        }

    if resolved_key not in GEMINI_STAGES:
        return {"ok": False, "error": f"没有对应的交接模板 {resolved_key!r}"}
    return _gemini_packet(proj_dir, state, resolved_key, extra)


def data_peer_phase(project: Path, state: dict) -> bool:
    """A second dispatch within the same data round is a review, not fresh collection."""
    if not is_v2(state):
        return False
    row = _scan_data(project, state, stage_round(state, "02_data"))
    return all(_complete(row[k]) for k in ("gemini_status", "codex_status"))


def render_stage_prompt(project: Path, stage_key: str, extra: str = "") -> str:
    """Bind the shared templates to the selected stage's own round and repeat instructions."""
    from .context_builder import build_stage_prompt

    state = load_state(project)
    sid = (CODEX_STAGES | GEMINI_STAGES)[stage_key]
    note = (state.get("stages", {}).get(sid) or {}).get("extra_note", "")
    instructions = list(dict.fromkeys(s.strip() for s in (note, extra) if s.strip()))
    if is_v2(state):
        if sid == "03_draft":
            instructions.append("初稿请同时生成 03_draft/draft_summary.xlsx，逐项列出章节与待回填要点。")
        if sid == "02_data":
            instructions.append("两端采集完成后再互评，各自在本轮批次目录写 peer_review.md。汇总报告须记录双方互评与取舍。")
            if data_peer_phase(project, state):
                instructions.append("本轮双端已交卷。仅执行互评和待完成的汇总，不重复检索，不覆盖独立采集记录。")
        if stage_key == "second_review_gemini":
            number = stage_round(state, sid)
            instructions.append(f"双方意见齐备后将共识矩阵保存到 06_review/second_review/consensus_r{number}.md 与同名 .xlsx。")
    prompt = build_stage_prompt(project, stage_key, extra_instructions="\n".join(instructions))
    if is_v2(state) and sid in ("06a_first_review", "06b_second_review"):
        # The shared builder still renders one legacy review_round counter.
        number = stage_round(state, sid)
        prompt = re.sub(r"Round \d+", f"Round {number}", prompt, count=1)
        prompt = re.sub(r"(06_review/(?:first_review/first_review_rigor|second_review/gemini_editor)_r)\d+(?=\.md)",
                        lambda m: m[1] + str(number), prompt)
    elif not is_v2(state) and sid == "02_data":
        # Preserve v1 canonical data paths. Never create round_1 or opt a legacy project in via a prompt.
        prompt = f"# 六阶段项目数据任务\n项目目录 {project.as_posix()}\n研究主题 {state['topic']}\n"
        prompt += f"约束条件 {state.get('constraints') or '无'}\n"
        prompt += _read_report(str(project / "01_proposal/proposal.md"))[:12000] + "\n"
        prompt += _read_report(str(project / "01_proposal/data_requirements.md"))[:8000] + "\n"
        task = ("在 02_data/codex_sources/ 编写、运行采集与清洗脚本，保留原始数据和质量核查记录。"
                "按输入 Schema 返回 JSON，由程序保存为 codex_data_report.json。"
                if stage_key == "data_codex" else
                "将可核验文献记录写入 02_data/gemini_sources/literature_notes.md，"
                "结合 Codex 数据报告生成 02_data/merged_data_catalog.md。")
        prompt += "\n## 旧版六阶段项目数据交接\n" + task + "\n" + "\n".join(instructions)
    return prompt


def _gemini_packet(proj_dir: Path, state: dict, g_key: str, extra: str) -> dict[str, Any]:
    slug = state["slug"]
    cur_stage = state["current_stage"]
    prompt_text = render_stage_prompt(proj_dir, g_key, extra)
    packet_path = proj_dir / "00_meta" / "latest_handoff_for_gemini.md"
    packet_path.write_text(prompt_text, encoding="utf-8")

    short_instruction = (
        f"请继续 GC-ARIS 合作项目 `{slug}`（{state['title']}）的阶段 `{g_key}`，"
        f"完整交接包已生成在 `{packet_path.as_posix()}`，请直接读取并推进。"
    )
    append_handoff_log(
        proj_dir,
        from_engine="Codex",
        to_engine="Gemini",
        stage_id=cur_stage,
        action=f"gemini-packet:{g_key}",
        detail=f"已生成 Gemini 交接包 `{packet_path.name}`",
        status="ready",
    )
    append_timeline(proj_dir, "handoff", cur_stage, f"已生成交接包给 Gemini (`{g_key}`)")
    return {
        "ok": True,
        "target_engine": "gemini",
        "slug": slug,
        "stage_key": g_key,
        "packet_path": str(packet_path),
        "copy_instruction": short_instruction,
        "message": f"已生成 Gemini 交接包（`{packet_path.name}`），可直接复制到 Antigravity 对话继续推进。",
    }
