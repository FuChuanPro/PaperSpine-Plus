"""Project scaffolding, state machine persistence, timeline, and claims ledger."""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import threading
from copy import deepcopy
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
from typing import Any

from . import config_loader
from .config_loader import PROJECTS_DIR, ROOT_DIR, load_pipeline_config, load_profile

SHARED_PROJECTS_REG = ROOT_DIR / ".runtime" / "shared_projects.json"
STAGE_DIRS = {
    "01_proposal": "01_proposal", "01b_journal_anchor": "01b_journal_anchor",
    "02_data": "02_data", "03_draft": "03_draft", "04_experiments": "04_experiments",
    "05_conclusion": "05_conclusion", "06a_first_review": "06_review/first_review",
    "06b_second_review": "06_review/second_review",
}
DATA_BATCHES = ("gemini_batch", "codex_batch", "merged")
_ROUND_LOCK = threading.Lock()

def _read_builtin_yaml(path: Path) -> dict[str, Any]:
    """Small safe fallback for shipped maps, lists, JSON scalars and literal profile blocks."""
    lines = iter(path.read_text(encoding="utf-8-sig").splitlines())
    tokens = []
    for raw in lines:
        text = raw.lstrip()
        if not text or text.startswith("#"):
            continue
        indent = len(raw) - len(text)
        if text.endswith(": |"):
            # The built-in profile fields are top-level literal blocks.
            tokens.append((indent, text[:-1].strip(), []))
        elif tokens and tokens[-1][2] is not None and indent > tokens[-1][0]:
            tokens[-1][2].append(raw[tokens[-1][0] + 2:])
        elif re.match(r"^- [\w-]+:", text):
            tokens.extend(((indent, "-", None), (indent + 2, text[2:], None)))
        else:
            tokens.append((indent, text, None))

    def block(index, indent):
        sequence = tokens[index][1].startswith("-")
        output = [] if sequence else {}
        while index < len(tokens) and tokens[index][0] == indent:
            _, line, literal = tokens[index]
            index += 1
            if sequence:
                if not line.startswith("-"):
                    raise ValueError(f"Invalid sequence in {path.name}")
                raw = line[1:].strip()
            else:
                key, sep, raw = line.partition(":")
                if not sep or not key:
                    raise ValueError(f"Invalid key in {path.name}: {line}")
                raw = raw.strip()
            if literal is not None:
                value = "\n".join(literal) + "\n"
            elif raw:
                value = json.loads(raw)
            elif index < len(tokens) and tokens[index][0] > indent:
                value, index = block(index, tokens[index][0])
            else:
                raise ValueError(f"Missing value in {path.name}: {line}")
            if sequence:
                output.append(value)
            else:
                output[key] = value
        return output, index

    if not tokens:
        return {}
    result, end = block(0, 0)
    if end != len(tokens) or not isinstance(result, dict):
        raise ValueError(f"Unsupported YAML layout in {path.name}")
    return result


# All existing entry points (including the prompt builder and Codex bridge) call
# config_loader.load_yaml indirectly. Keep the full loader if already available.
if find_spec("yaml") is None:
    config_loader.load_yaml = _read_builtin_yaml




def is_v2(state: dict[str, Any]) -> bool:
    return str(state.get("schema_version")) == "2.0" or "01b_journal_anchor" in (state.get("stages") or {})


def stage_round(state: dict[str, Any], stage_id: str) -> int:
    """v2 revision counts explicit reruns, not successful completions."""
    info = (state.get("stages") or {}).get(stage_id) or {}
    track = (state.get("parallel_tracks") or {}).get(stage_id) or {}
    number = state.get("data_round") if stage_id == "02_data" else None
    try:
        return max(1, int(number or track.get("round") or (int(info.get("revision") or 0) + 1)))
    except (TypeError, ValueError):
        return 1


def new_data_round() -> dict[str, Any]:
    return {
        "gemini_status": "pending", "codex_status": "pending", "peer_review_status": "pending",
        "has_simulation_or_manual_blueprint": False, "reports": {"md": "", "xlsx": ""},
    }


def new_parallel_track(stage_id: str, number: int) -> dict[str, Any]:
    track = {"round": number, "gemini_status": "pending", "codex_status": "pending"}
    if stage_id == "02_data":
        track.update(peer_review_status="pending", merge_status="pending")
    else:
        track["consensus_status"] = "pending"
    return track


def empty_review_summary() -> dict[str, Any]:
    return {
        "first_review_rigor_score": None, "second_review_editorial_score": None,
        "innovation_edge_score": None, "anti_defensiveness_warning": False, "anti_defensiveness_notes": "",
    }


def validate_journal_targets(state: dict[str, Any]) -> None:
    journals = state.get("journal_targets") or []
    fields = {"name", "tier", "word_limit", "citation_style", "style_focus", "active"}
    if not isinstance(journals, list) or not 1 <= len(journals) <= 3:
        raise ValueError("请锚定 1–3 本目标期刊。")
    for item in journals:
        if (not isinstance(item, dict) or not fields.issubset(item)
                or not isinstance(item["active"], bool) or not isinstance(item["name"], str)
                or not item["name"].strip()):
            raise ValueError("目标期刊须包含刊名、梯队、字数、引文体例、风格焦点及激活标记。")
    names = {str(item["name"]).strip().casefold() for item in journals}
    active = [item["name"] for item in journals if item["active"]]
    if len(names) != len(journals) or len(active) != 1 or active[0] != state.get("active_journal"):
        raise ValueError("目标期刊不能重复，须由 active_journal 指定唯一激活的主投期刊。")


def list_registered_external_project_dirs() -> list[Path]:
    if not SHARED_PROJECTS_REG.exists():
        return []
    try:
        data = json.loads(SHARED_PROJECTS_REG.read_text(encoding="utf-8"))
        paths: list[Path] = []
        for raw in data.get("paths") or []:
            p = Path(str(raw))
            if p.exists() and (p / "00_meta" / "state.json").exists():
                paths.append(p)
        return paths
    except Exception:
        return []


def utc_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def sanitize_slug(slug: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-\u4e00-\u9fff]+", "-", slug.strip()).strip("-")
    if not cleaned:
        raise ValueError("Project slug cannot be empty.")
    return cleaned


def project_dir_for(slug: str) -> Path:
    cleaned = sanitize_slug(slug)
    for ext in list_registered_external_project_dirs():
        if ext.name == slug or ext.name == cleaned:
            return ext
        try:
            st = json.loads((ext / "00_meta" / "state.json").read_text(encoding="utf-8"))
            if st.get("slug") in (slug, cleaned) or st.get("title") == slug:
                return ext
        except Exception:
            continue
    return PROJECTS_DIR / cleaned


def state_path_for(project_dir: Path) -> Path:
    return project_dir / "00_meta" / "state.json"


def load_state(project_dir: Path) -> dict[str, Any]:
    path = state_path_for(project_dir)
    if not path.exists():
        raise FileNotFoundError(f"State file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_state(project_dir: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    path = state_path_for(project_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Readers poll while both harnesses work. Never expose half a JSON document.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as fh:
        tmp = Path(fh.name)
        try:
            json.dump(state, fh, ensure_ascii=False, indent=2)
        except BaseException:
            fh.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def append_timeline(project_dir: Path, actor: str, stage: str, message: str) -> None:
    timeline_path = project_dir / "00_meta" / "timeline.md"
    timeline_path.parent.mkdir(parents=True, exist_ok=True)
    if not timeline_path.exists():
        timeline_path.write_text("# Research Timeline\n\n", encoding="utf-8")
    entry = f"- `{utc_now()}` | **{actor}** | `{stage}` | {message}\n"
    with timeline_path.open("a", encoding="utf-8") as fh:
        fh.write(entry)


def init_project(
    slug: str,
    title: str,
    topic: str,
    mode: str | None = None,
    profile: str | None = None,
    constraints: str = "",
) -> Path:
    pipeline = load_pipeline_config()
    selected_mode = mode or pipeline.get("default_mode", "gate")
    selected_profile = profile or pipeline.get("default_profile", "general")
    if selected_mode not in ("gate", "auto"):
        raise ValueError(f"Unsupported mode '{selected_mode}'. Use 'gate' or 'auto'.")
    # Validate profile exists
    profile_cfg = load_profile(selected_profile)

    proj_dir = project_dir_for(slug)
    if proj_dir.exists() and state_path_for(proj_dir).exists():
        raise FileExistsError(f"Project already exists: {proj_dir}")

    subdirs = [
        "00_meta/codex_runs",
        "01_proposal",
        "01b_journal_anchor",
        *(f"02_data/round_1/{batch}" for batch in DATA_BATCHES),
        "02_data/gemini_sources",
        "02_data/codex_sources/scripts",
        "02_data/codex_sources/raw",
        "02_data/codex_sources/processed",
        "03_draft/sections",
        "04_experiments/code",
        "04_experiments/logs",
        "04_experiments/figures",
        "05_conclusion",
        "06_review/history",
        "06_review/first_review",
        "06_review/second_review",
    ]
    for rel in subdirs:
        (proj_dir / rel).mkdir(parents=True, exist_ok=True)

    now = utc_now()
    stages_status = {
        s["id"]: {
            "name": s["name"],
            "owner": s["owner"],
            "status": "pending",
            "revision": 0,
            "last_updated": None,
        }
        for s in pipeline.get("stages", [])
    }
    stages_status["01_proposal"]["status"] = "in_progress"
    stages_status["01_proposal"]["last_updated"] = now

    state: dict[str, Any] = {
        "schema_version": "2.0",
        "slug": sanitize_slug(slug),
        "title": title,
        "topic": topic,
        "constraints": constraints,
        "mode": selected_mode,
        "profile": selected_profile,
        "profile_display_name": profile_cfg.get("display_name", selected_profile),
        "current_stage": "01_proposal",
        "journal_targets": [],
        "active_journal": None,
        "data_round": 1,
        "data_rounds": {"1": new_data_round()},
        "parallel_tracks": {
            stage: new_parallel_track(stage, 1) for stage in ("02_data", "06b_second_review")
        },
        "review_summary": empty_review_summary(),
        "review_round": 0,
        "latest_review_score": None,
        "latest_review_verdict": None,
        "codex_sessions": {
            "data_codex": None,
            "experiments": None,
            "first_review": None,
            "second_review_codex": None,
            "review": None,
        },
        "stages": stages_status,
        "created_at": now,
        "updated_at": now,
    }
    brief_md = (
        f"# 项目总览：{title}\n\n"
        f"- **同名项目标识**: `{state['slug']}`\n"
        f"- **双端共同文件夹**: `{proj_dir.as_posix()}`\n"
        f"- **运行模式**: `{selected_mode}`（`gate`=人工闸门 / `auto`=自动闭环）\n"
        f"- **学科配置**: `{selected_profile}` ({state['profile_display_name']})\n"
        f"- **创建时间**: `{now}`\n\n"
        f"## 研究主题与目标\n\n{topic}\n\n"
        f"## 约束条件与补充要求\n\n{constraints or '（暂无额外约束，可随时补充编辑此文件）'}\n"
    )
    (proj_dir / "00_meta" / "project_brief.md").write_text(brief_md, encoding="utf-8")

    # Write shared-folder instructions for BOTH Harnesses (GEMINI.md for Antigravity, AGENTS.md for Codex/ChatGPT)
    shared_guide = (
        f"# 双端同名合作项目：{title} (`{state['slug']}`)\n\n"
        f"- **共同工作目录**: `{proj_dir.as_posix()}`\n"
        f"- **分工原则**:\n"
        "  - **Gemini** 负责 01_proposal、01b_journal_anchor（1–3 刊）、03_draft、05_conclusion。\n"
        "  - **Codex** 负责 04_experiments、06a_first_review（严谨性核查与建设性修复）。\n"
        "  - 02_data 同题并行采集，按轮分轨归档后互评汇总。06b_second_review 双端独立评审后汇合，交用户决策。\n"
        "  - 每轮报告同时提供 .md 和 .xlsx。仿真与人工采集须说明详细数据要求和理想化数据趋向。\n"
        f"- **实时交接文件**: `00_meta/state.json`、`00_meta/handoff_log.jsonl`、`00_meta/latest_handoff_for_gemini.md`。\n"
    )
    (proj_dir / "GEMINI.md").write_text(shared_guide, encoding="utf-8")
    (proj_dir / "AGENTS.md").write_text(shared_guide, encoding="utf-8")

    state["shared_folder"] = str(proj_dir)
    save_state(proj_dir, state)

    # Initialize empty claims ledger
    claims_path = proj_dir / "00_meta" / "claims_ledger.jsonl"
    if not claims_path.exists():
        claims_path.write_text("", encoding="utf-8")

    append_timeline(
        proj_dir,
        actor="system",
        stage="init",
        message=f"初始化研究项目 '{title}' (mode={selected_mode}, profile={selected_profile})",
    )
    return proj_dir


def update_stage_status(
    project_dir: Path,
    stage_id: str,
    status: str,
    actor: str = "system",
    note: str = "",
    set_current: bool = False,
) -> dict[str, Any]:
    state = load_state(project_dir)
    if is_v2(state) and stage_id not in state["stages"]:
        raise ValueError(f"项目没有阶段 {stage_id!r}")
    if stage_id in state["stages"]:
        stage_info = state["stages"][stage_id]
        if is_v2(state) and stage_id == "01b_journal_anchor" and status in ("done", "completed"):
            validate_journal_targets(state)
        if status == "done" and not is_v2(state):
            stage_info["revision"] = int(stage_info.get("revision", 0)) + 1
        stage_info["status"] = status
        stage_info["last_updated"] = utc_now()
    if set_current:
        state["current_stage"] = stage_id
    save_state(project_dir, state)
    if note:
        append_timeline(project_dir, actor=actor, stage=stage_id, message=note)
    return state


def repeat_stage_round(project_dir: Path, stage_id: str, extra_note: str = "") -> dict[str, Any]:
    """Reopen one stage without migrating a legacy project or deleting any prior output."""
    with _ROUND_LOCK:
        state = load_state(project_dir)
        v2 = is_v2(state)
        if stage_id not in state["stages"] or stage_id not in (STAGE_DIRS if v2 else (*STAGE_DIRS, "06_review")):
            raise ValueError(f"项目没有阶段 {stage_id!r}")
        info = state["stages"][stage_id]
        old = stage_round(state, stage_id)
        number = old + 1
        root = project_dir / STAGE_DIRS.get(stage_id, stage_id)
        now = utc_now()
        prior = {"round": old, "stage": deepcopy(info), "archived_at": now,
                 "codex_sessions": deepcopy(state.get("codex_sessions", {}))}
        if v2:
            # Snapshot file-backed progress as well as the explicit state before
            # resetting a track. The scanner itself never writes to the project.
            from .handoff import review_files, scan_project_v2_artifacts
            snapshot = scan_project_v2_artifacts(project_dir, state)
            prior["reports"] = snapshot["reports_by_stage"][stage_id]
        if v2 and stage_id in ("02_data", "06b_second_review"):
            tracks = state.setdefault("parallel_tracks", {})
            prior["parallel_track"] = snapshot["parallel_tracks"][stage_id]
            tracks[stage_id] = new_parallel_track(stage_id, number)
        if v2 and stage_id == "02_data":
            rounds = state.setdefault("data_rounds", {})
            if str(number) in rounds:
                raise ValueError(f"数据第 {number} 轮已有记录，未覆盖。")
            previous = rounds.setdefault(str(old), new_data_round())
            observed = next(row for row in snapshot["data_rounds_history"] if row["round"] == old)
            for key in ("gemini_status", "codex_status", "peer_review_status", "merge_status",
                        "has_simulation_or_manual_blueprint"):
                previous[key] = observed[key]
            if any(observed["reports"].values()):
                previous["reports"] = observed["reports"]
            state["data_round"] = number
            rounds[str(number)] = new_data_round()
            dest = root / f"round_{number}"
            dest.mkdir(parents=True, exist_ok=False)
            for batch in DATA_BATCHES:
                (dest / batch).mkdir()
        elif v2:
            # Reviews have immutable _rN names. Other stages have fixed working
            # filenames, so snapshot their files before a new run can replace them.
            if stage_id in ("06a_first_review", "06b_second_review"):
                if review_files(project_dir, stage_id, number):
                    raise ValueError(f"{stage_id} 第 {number} 轮已有产物，未覆盖。")
                summary = state.setdefault("review_summary", empty_review_summary())
                prior["review_summary"] = snapshot["review_summary"]
                for key, value in empty_review_summary().items():
                    if key.startswith("first_review") == (stage_id == "06a_first_review"):
                        summary[key] = value
            else:
                if stage_id == "01b_journal_anchor":
                    prior.update(journal_targets=state.get("journal_targets"), active_journal=state.get("active_journal"))
                archive = project_dir / "00_meta" / "round_history" / stage_id / f"round_{old}"
                if root.is_dir():
                    shutil.copytree(root, archive, symlinks=True)
                    prior["archive"] = str(archive.relative_to(project_dir))
                    prior["reports"] = {
                        ext: str(archive / Path(path).relative_to(root.resolve())) if path else ""
                        for ext, path in prior["reports"].items()
                    }
            (root / f"round_{number}").mkdir(parents=True, exist_ok=True)
        elif root.is_dir():
            # A requested v1 repeat keeps the original working paths and counters.
            archive = project_dir / "00_meta" / "round_history" / stage_id / f"round_{old}"
            shutil.copytree(root, archive, symlinks=True)
            prior["archive"] = str(archive.relative_to(project_dir))

        state.setdefault("stage_history", {}).setdefault(stage_id, []).append(prior)
        info.update(status="in_progress", revision=int(info.get("revision") or 0) + 1,
                    last_updated=now, extra_note=extra_note.strip())
        state.update(current_stage=stage_id, lifecycle_phase="in_progress")
        save_state(project_dir, state)
        append_timeline(project_dir, "user", stage_id, f"加跑第 {number} 轮 {extra_note.strip()}".rstrip())
        return state
