"""Unified CLI for Gemini-Codex ARIS (GC-ARIS)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

# Ensure package root is importable when run as `python core/cli.py`
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.auditor import run_static_audit, validate_review_payload
from core.codex_bridge import check_codex_health, run_codex_task
from core.config_loader import (
    SCHEMAS_DIR,
    ROOT_DIR,
    get_stage_config,
    list_profiles,
    load_pipeline_config,
)
from core.handoff import (
    CODEX_STAGES, GEMINI_STAGES, data_peer_phase, render_stage_prompt, scan_project_v2_artifacts, trigger_repeat_round,
)
from core.dashboard import run_dashboard_server
from core.harness_launcher import ensure_harnesses_running, get_harnesses_runtime_status
from core.monitor import (
    get_project_live_status,
    list_all_projects,
    list_antigravity_sessions,
    list_associated_codex_sessions,
    summarize_harness_state,
)
from core.notifier import detect_foreground_game_state, send_windows_toast
from core.quota_tracker import get_all_quotas, save_antigravity_manual_snapshot
from core.state_manager import (
    STAGE_DIRS,
    append_timeline,
    empty_review_summary,
    init_project,
    is_v2,
    load_state,
    new_data_round,
    new_parallel_track,
    project_dir_for,
    save_state,
    stage_round,
    update_stage_status,
)


def _format_review_markdown(review: dict[str, Any], policy_notes: list[str]) -> str:
    dims = review.get("dimension_scores", {})
    lines = [
        f"# 对抗审稿报告（第 {review.get('review_round', '?')} 轮）",
        "",
        f"- **综合评分**: `{review.get('overall_score')}` / 10",
        f"- **最终判决**: `{review.get('verdict')}`",
    ]
    if policy_notes:
        lines.append("- **系统硬门控覆写说明**: " + "；".join(policy_notes))
    lines.extend(
        [
            "",
            "## 分维度评分",
            "",
            "| 维度 | 分数 (/10) |",
            "| :--- | :---: |",
            f"| 创新性 (novelty) | {dims.get('novelty', '-')} |",
            f"| 方法严谨性 (methodology_rigor) | {dims.get('methodology_rigor', '-')} |",
            f"| 实验充分性 (experiment_sufficiency) | {dims.get('experiment_sufficiency', '-')} |",
            f"| 统计合规性 (statistical_validity) | {dims.get('statistical_validity', '-')} |",
            f"| 证据一致性 (evidence_consistency) | {dims.get('evidence_consistency', '-')} |",
            f"| 写作逻辑与清晰度 (writing_clarity) | {dims.get('writing_clarity', '-')} |",
            "",
            "## 执行摘要",
            "",
            review.get("executive_summary", ""),
            "",
            "## Evidence-to-Claim 审计表",
            "",
            "| Claim ID | 状态 | 核验依据 | 说明 |",
            "| :--- | :---: | :--- | :--- |",
        ]
    )
    for item in review.get("evidence_claim_audit", []):
        lines.append(
            f"| `{item.get('claim_id', '')}` | `{item.get('status', '')}` | "
            f"`{item.get('checked_against', '')}` | {item.get('note', '').replace('|', '/')} |"
        )
    lines.extend(["", "## 发现的问题与修订清单", ""])
    for issue in review.get("issues", []):
        lines.append(
            f"- **[{issue.get('severity', '').upper()}] `{issue.get('id', '')}` -> `{issue.get('stage_target', '')}`** "
            f"({issue.get('location', '')}): {issue.get('description', '')}\n"
            f"  - **具体修改建议**: {issue.get('concrete_fix', '')}"
        )
    actions = review.get("required_actions_by_owner", {})
    lines.extend(["", "## 分工修订任务单", "", "### Gemini 负责修订"])
    for act in actions.get("gemini", []) or ["（无）"]:
        lines.append(f"- {act}")
    lines.extend(["", "### Codex / GPT 负责修订"])
    for act in actions.get("codex", []) or ["（无）"]:
        lines.append(f"- {act}")
    lines.extend(["", "## 论文亮点"])
    for s in review.get("strengths", []):
        lines.append(f"- {s}")
    lines.append("")
    return "\n".join(lines)


def _enforce_review_policy(review: dict[str, Any], pipeline: dict[str, Any]) -> list[str]:
    """Deterministic ARIS Assurance Layer override: prevent false ACCEPT verdicts."""
    notes: list[str] = []
    cfg = pipeline.get("review_loop", {})
    pass_score = float(cfg.get("pass_score", 7.5))
    min_dim = float(cfg.get("min_dimension_score", 6.5))

    overall = float(review.get("overall_score", 0.0))
    dims = review.get("dimension_scores", {})
    low_dims = [k for k, v in dims.items() if float(v) < min_dim]
    critical_issues = [i for i in review.get("issues", []) if i.get("severity") == "critical"]
    bad_claims = [
        c
        for c in review.get("evidence_claim_audit", [])
        if c.get("status") in ("contradicted", "unsupported")
    ]

    if review.get("verdict") == "ACCEPT":
        if overall < pass_score:
            notes.append(f"综合分 {overall} < 阈值 {pass_score}")
        if low_dims:
            notes.append(f"存在低于 {min_dim} 的短板维度: {low_dims}")
        if critical_issues:
            notes.append(f"存在 {len(critical_issues)} 个 critical 级别问题")
        if bad_claims:
            notes.append(f"存在 {len(bad_claims)} 条未证实或与证据矛盾的论断")

        if notes:
            # Choose the earliest blocking stage target
            priority = {
                "01_proposal": "REVISE_PROPOSAL",
                "02_data": "REVISE_DATA",
                "04_experiments": "REVISE_EXPERIMENTS",
                "03_draft": "REVISE_CONCLUSION_OR_DRAFT",
                "05_conclusion": "REVISE_CONCLUSION_OR_DRAFT",
            }
            chosen = "REVISE_CONCLUSION_OR_DRAFT"
            for stage_key, verdict_name in priority.items():
                if any(i.get("stage_target") == stage_key for i in critical_issues):
                    chosen = verdict_name
                    break
            review["verdict"] = chosen
            notes.append(f"已自动将判决覆写为 {chosen}")
    return notes


def cmd_doctor(_args: argparse.Namespace) -> int:
    health = check_codex_health()
    payload = {
        "codex": health,
        "profiles": list_profiles(),
        "python": sys.version.split()[0],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if health.get("installed") else 1


def cmd_init(args: argparse.Namespace) -> int:
    proj_dir = init_project(
        slug=args.slug,
        title=args.title,
        topic=args.topic,
        mode=args.mode,
        profile=args.profile,
        constraints=args.constraints or "",
    )
    print(json.dumps({"status": "initialized", "project_dir": str(proj_dir)}, ensure_ascii=False, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    proj_dir = project_dir_for(args.slug)
    state = load_state(proj_dir)
    print(json.dumps(state, ensure_ascii=False, indent=2))
    return 0


def cmd_set_mode(args: argparse.Namespace) -> int:
    proj_dir = project_dir_for(args.slug)
    state = load_state(proj_dir)
    state["mode"] = args.mode
    save_state(proj_dir, state)
    append_timeline(proj_dir, "user", state["current_stage"], f"切换运行模式为 {args.mode}")
    print(json.dumps({"slug": state["slug"], "mode": state["mode"]}, ensure_ascii=False, indent=2))
    return 0


def cmd_mark_stage(args: argparse.Namespace) -> int:
    proj_dir = project_dir_for(args.slug)
    if args.next_stage and is_v2(load_state(proj_dir)) and args.next_stage not in (*STAGE_DIRS, "completed"):
        raise ValueError(f"未知下一阶段 {args.next_stage!r}")
    state = update_stage_status(
        proj_dir,
        stage_id=args.stage,
        status=args.status,
        actor=args.actor,
        note=args.note or f"标记阶段 {args.stage} 为 {args.status}",
        set_current=args.set_current,
    )
    if args.next_stage:
        state["current_stage"] = args.next_stage
        if args.next_stage in state["stages"] and state["stages"][args.next_stage]["status"] == "pending":
            state["stages"][args.next_stage]["status"] = "in_progress"
        save_state(proj_dir, state)
    print(json.dumps({"current_stage": state["current_stage"], "stage": state["stages"].get(args.stage)}, ensure_ascii=False, indent=2))
    return 0


def cmd_render_prompt(args: argparse.Namespace) -> int:
    proj_dir = project_dir_for(args.slug)
    prompt = render_stage_prompt(proj_dir, args.stage_key, args.extra or "")
    print(prompt)
    return 0


def cmd_repeat_round(args: argparse.Namespace) -> int:
    result = trigger_repeat_round(args.slug, args.stage_id, args.extra)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


def cmd_audit(args: argparse.Namespace) -> int:
    proj_dir = project_dir_for(args.slug)
    report = run_static_audit(proj_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 2



_REVIEW_LABELS = {
    "rigor_score": "严谨性评分", "concept_audit": "概念核查", "invented_or_ungrounded": "生造或悬空概念",
    "operationalization": "概念操作化", "math_and_experiment_audit": "计算与实验",
    "formulas": "公式", "calculations": "统计计算", "code_and_logs": "代码与日志",
    "figure_table_backfill": "图表回填", "evidence_claim_audit": "结论与证据", "claim": "主张",
    "evidence": "依据", "status": "核查结论", "citation_and_reproducibility_audit": "引文与可复现性",
    "constructive_repair_plan": "建设性修复方案", "verdict": "审稿判断", "target_journal": "主投期刊",
    "journal_fit": "期刊契合度", "editorial_acceptance_potential": "编辑录用潜力",
    "innovation_edge_score": "创新锋芒评分", "innovation_assessment": "创新增量",
    "anti_defensiveness_check": "反防御检查", "overly_defensive": "过度防御",
    "warnings": "警告", "positive_reframing_suggestions": "积极改写建议", "priority_revisions": "优先修订项",
}


def _review_rows(value: Any, label: str = ""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _review_rows(child, " · ".join(filter(None, (label, _REVIEW_LABELS.get(key, key)))))
    elif isinstance(value, list):
        if not value:
            yield label, "无"
        for i, child in enumerate(value, 1):
            yield from _review_rows(child, f"{label} {i}")
    else:
        yield label, ("是" if value else "否") if isinstance(value, bool) else str(value)


def _review_workbook(title: str, rows: list[tuple[str, str]]) -> bytes:
    """One filterable worksheet. User/model text stays literal, including values beginning with '='."""
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package = "http://schemas.openxmlformats.org/package/2006/relationships"
    mime = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    data = [(title, "核查结果与依据", "修订决定")]
    for label, text in rows:
        # Keep long items fully editable within Excel's cell and row-height limits.
        data.extend((label, text[i:i + 600], "") for i in range(0, max(1, len(text)), 600))
    body = []
    for i, row in enumerate(data, 1):
        lines = sum(1 + len(s) // 38 for s in row[1].splitlines())
        height = min(400, max(34, lines * 18 + 10))
        body.append(f'<row r="{i}" ht="{height}" customHeight="1">')
        for column, text in zip("ABC", row):
            clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
            body.append(f'<c r="{column}{i}" t="inlineStr" s="{int(i == 1)}"><is>'
                        f'<t xml:space="preserve">{escape(clean)}</t></is></c>')
        body.append("</row>")
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{mime}.sheet.main+xml"/>'
                   f'<Override PartName="/xl/styles.xml" ContentType="{mime}.styles+xml"/>'
                   f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{mime}.worksheet+xml"/></Types>')
        z.writestr("_rels/.rels", f'<Relationships xmlns="{package}"><Relationship Id="rId1" '
                   f'Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets>'
                   f'<sheet name="{title}" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{package}">'
                   f'<Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/>'
                   f'<Relationship Id="rId2" Type="{rel}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'<styleSheet xmlns="{main}">'
                   '<fonts count="2"><font><sz val="11"/><name val="等线"/></font>'
                   '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="等线"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill>'
                   '<fill><patternFill patternType="gray125"/></fill>'
                   '<fill><patternFill patternType="solid"><fgColor rgb="FF284261"/></patternFill></fill></fills>'
                   '<borders count="1"><border/></borders><cellStyleXfs count="1">'
                   '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2">'
                   '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">'
                   '<alignment vertical="center" wrapText="1"/></xf>'
                   '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFill="1" applyFont="1" '
                   'applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf></cellXfs>'
                   '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{main}"><sheetViews>'
                   '<sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" '
                   'state="frozen"/></sheetView></sheetViews><cols><col min="1" max="1" width="42" customWidth="1"/>'
                   '<col min="2" max="2" width="86" customWidth="1"/><col min="3" max="3" width="24" customWidth="1"/>'
                   f'</cols><sheetData>{"".join(body)}</sheetData><autoFilter ref="A1:C{len(data)}"/></worksheet>')
    return stream.getvalue()


def _review_path(project: Path, sid: str, number: int) -> Path:
    prefix = "first_review_rigor" if sid == "06a_first_review" else "codex_editor"
    return project / STAGE_DIRS[sid] / f"{prefix}_r{number}"


def _publish_review(base: Path, title: str, data: dict) -> dict[str, str]:
    rows = list(_review_rows(data))
    md = f"# {title}\n\n" + "\n\n".join(f"**{label}**  \n{value}" for label, value in rows) + "\n"
    files = {"xlsx": _review_workbook(title, rows), "md": md.encode(),
             "json": json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False).encode()}
    base.parent.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for ext, content in files.items():
            path = base.with_suffix("." + ext)
            with path.open("xb") as fh:
                created.append(path)
                fh.write(content)
    except OSError:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return {ext: str(base.with_suffix("." + ext)) for ext in files}

def _set_codex_track(state: dict, sid: str, number: int, status: str) -> None:
    if not is_v2(state) or sid not in ("02_data", "06b_second_review"):
        return
    tracks = state.setdefault("parallel_tracks", {})
    tracks.setdefault(sid, new_parallel_track(sid, number))["codex_status"] = status
    if sid == "02_data":
        state.setdefault("data_rounds", {}).setdefault(str(number), new_data_round())["codex_status"] = status


def _finish_review(project: Path, state: dict, sid: str, number: int, data: dict) -> dict:
    first = sid == "06a_first_review"
    title = ("严谨性初审" if first else "Codex 编辑二审") + f" 第{number}轮"
    paths = _publish_review(_review_path(project, sid, number), title, data)
    info = state["stages"][sid]
    if first:
        state.setdefault("review_summary", empty_review_summary())["first_review_rigor_score"] = data["rigor_score"]
        info["status"] = {"PASS": "done", "REVISE": "needs_revision", "BLOCKED": "blocked"}[data["verdict"]]
        if info["status"] == "done":
            state["current_stage"] = "06b_second_review"
    else:
        # Codex's verdict alone is never the joint editorial decision.
        _set_codex_track(state, sid, number, "done")
        observed = scan_project_v2_artifacts(project, state)
        state["parallel_tracks"][sid] = observed["parallel_tracks"][sid]
        state["review_summary"] = observed["review_summary"]
        info["status"] = "in_progress"
    append_timeline(project, "codex", sid, f"{title}已归档，审稿判断 {data['verdict']}。")
    return {"round": number, "verdict": data["verdict"], "next_stage": state["current_stage"],
            **{"report_" + key: path for key, path in paths.items()}}


def cmd_codex_run(args: argparse.Namespace) -> int:
    proj_dir = project_dir_for(args.slug)
    pipeline = load_pipeline_config()
    state = load_state(proj_dir)

    stage_id = CODEX_STAGES[args.stage_key]
    v2 = is_v2(state)
    review_v2 = args.stage_key in ("first_review", "second_review_codex")
    peer_phase = stage_id == "02_data" and data_peer_phase(proj_dir, state)
    number = stage_round(state, stage_id)
    if (review_v2 and not v2) or (args.stage_key == "review" and v2):
        print(json.dumps({"ok": False, "error": "审稿命令与项目版本不匹配。旧项目用 review，v2 用 first_review 或 second_review_codex。"}, ensure_ascii=False))
        return 1
    if args.stage_key == "review":
        sandbox, schema_path = "read-only", SCHEMAS_DIR / "review_verdict.schema.json"
    else:
        spec = get_stage_config(pipeline, stage_id)
        sandbox, schema_path = spec["codex_sandbox"], ROOT_DIR / spec["codex_schema"]
    if review_v2:
        base = _review_path(proj_dir, stage_id, number)
        if any(base.with_suffix(ext).exists() for ext in (".json", ".md", ".xlsx")):
            print(json.dumps({"ok": False, "error": f"第 {number} 轮已有产物，请用 repeat-round 加跑。"}, ensure_ascii=False))
            return 1

    if (review_v2 or args.stage_key == "review") and pipeline.get("review_loop", {}).get("run_static_audit_before_review", True):
        run_static_audit(proj_dir)

    prompt = render_stage_prompt(proj_dir, args.stage_key, args.extra or "")

    resume_id = None
    if args.resume:
        resume_id = state.get("codex_sessions", {}).get(args.stage_key)
    elif (review_v2 or args.stage_key == "review") and pipeline.get("review_loop", {}).get("resume_reviewer_session", True):
        if (number > 1 if review_v2 else int(state.get("review_round", 0)) > 0) and not args.fresh:
            resume_id = state.get("codex_sessions", {}).get(args.stage_key)

    state = update_stage_status(
        proj_dir,
        stage_id,
        "in_progress",
        actor="codex",
        note=f"启动 Codex 任务 `{args.stage_key}` (sandbox={sandbox}, resume={bool(resume_id)})",
        set_current=True,
    )

    if v2 and stage_id in ("02_data", "06b_second_review"):
        if not peer_phase:
            _set_codex_track(state, stage_id, number, "in_progress")
        save_state(proj_dir, state)

    def fail_run(detail):
        latest = load_state(proj_dir)
        if v2 and stage_round(latest, stage_id) == number:
            if not peer_phase:
                _set_codex_track(latest, stage_id, number, "failed")
            if review_v2 and stage_id == "06a_first_review":
                latest["stages"][stage_id]["status"] = "blocked"
            save_state(proj_dir, latest)
        append_timeline(proj_dir, "codex", stage_id, f"本轮未归档，{detail}")
        print(json.dumps({"ok": False, "error_message": str(detail)}, ensure_ascii=False))
        return 1

    try:
        result = run_codex_task(
            project_dir=proj_dir, stage_key=args.stage_key, prompt_text=prompt, sandbox=sandbox,
            schema_path=schema_path, model=args.model, resume_session_id=resume_id, timeout_seconds=args.timeout,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        return fail_run(exc)

    state = load_state(proj_dir)
    if v2 and stage_round(state, stage_id) != number:
        return fail_run("项目已进入其他轮次，旧任务输出仅保留在 codex_runs 中。")
    if result.session_id:
        state.setdefault("codex_sessions", {})[args.stage_key] = result.session_id

    output_summary: dict[str, Any] = {
        "ok": result.ok,
        "returncode": result.returncode,
        "session_id": result.session_id,
        "jsonl_log": str(result.jsonl_log_path),
        "last_message_file": str(result.last_message_path),
    }

    if result.ok and not isinstance(result.parsed_json, dict):
        return fail_run("Codex 未返回 JSON 对象。")
    if result.ok and not result.parsed_json:
        return fail_run("Codex 返回了空对象。")
    if result.ok:
        data = result.parsed_json
        if review_v2:
            try:
                validate_review_payload(data, schema_path)
                if (stage_id == "06b_second_review" and state.get("active_journal")
                        and data["target_journal"].strip() != state["active_journal"].strip()):
                    raise ValueError("二审目标期刊与项目当前主投期刊不一致。")
                output_summary["review"] = _finish_review(proj_dir, state, stage_id, number, data)
            except (ValueError, OSError) as exc:
                return fail_run(exc)
        elif args.stage_key == "data_codex":
            out_json = proj_dir / "02_data" / "codex_sources" / "codex_data_report.json"
            payload = json.dumps(data, ensure_ascii=False, indent=2)
            if not peer_phase:
                out_json.parent.mkdir(parents=True, exist_ok=True)
                out_json.write_text(payload, encoding="utf-8")
            if v2:
                batch = proj_dir / "02_data" / f"round_{number}" / "codex_batch"
                batch.mkdir(parents=True, exist_ok=True)
                target = "codex_peer_review.json" if peer_phase else out_json.name
                (batch / target).write_text(payload, encoding="utf-8")
                status = "done" if data.get("status") == "completed" else data.get("status", "partial")
                if not peer_phase:
                    _set_codex_track(state, stage_id, number, status)
                snapshot = scan_project_v2_artifacts(proj_dir, state)
                state["parallel_tracks"][stage_id] = snapshot["parallel_tracks"][stage_id]
                record = next(r for r in snapshot["data_rounds_history"] if r["round"] == number)
                state["data_rounds"][str(number)].update(record)
            task = "互评" if peer_phase else "数据采集与体检"
            append_timeline(proj_dir, "codex", "02_data", f"Codex 侧{task}结果 {data.get('status')}")
        elif args.stage_key == "experiments":
            out_json = proj_dir / "04_experiments" / "codex_experiment_summary.json"
            out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            update_stage_status(
                proj_dir,
                "04_experiments",
                "done" if data.get("status") == "completed" else "in_progress",
                actor="codex",
                note=f"实验执行结束: status={data.get('status')}, runs={len(data.get('experiments_run', []))}",
            )
            state = load_state(proj_dir)
            if result.session_id:
                state.setdefault("codex_sessions", {})[args.stage_key] = result.session_id
            if data.get("status") == "completed":
                state["current_stage"] = "05_conclusion"
        elif args.stage_key == "review":
            round_num = int(state.get("review_round", 0)) + 1
            data["review_round"] = round_num
            policy_notes = _enforce_review_policy(data, pipeline)

            round_json = proj_dir / "06_review" / "history" / f"review_round_{round_num}.json"
            round_md = proj_dir / "06_review" / "history" / f"review_round_{round_num}.md"
            latest_json = proj_dir / "06_review" / "latest_review.json"
            latest_md = proj_dir / "06_review" / "latest_review.md"
            round_json.parent.mkdir(parents=True, exist_ok=True)

            rendered_md = _format_review_markdown(data, policy_notes)
            round_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            latest_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            round_md.write_text(rendered_md, encoding="utf-8")
            latest_md.write_text(rendered_md, encoding="utf-8")

            verdict = data["verdict"]
            next_stage = pipeline.get("verdict_routing", {}).get(verdict, "05_conclusion")
            max_rounds = int(pipeline.get("review_loop", {}).get("max_review_rounds", 3))

            state["review_round"] = round_num
            state["latest_review_score"] = data.get("overall_score")
            state["latest_review_verdict"] = verdict
            state["stages"]["06_review"]["status"] = "done" if verdict == "ACCEPT" else "in_progress"
            state["stages"]["06_review"]["revision"] = round_num
            state["current_stage"] = next_stage
            append_timeline(
                proj_dir,
                "codex",
                "06_review",
                f"第 {round_num} 轮评审完成: score={data.get('overall_score')}, verdict={verdict} -> next={next_stage}",
            )
            output_summary["review"] = {
                "round": round_num,
                "max_rounds": max_rounds,
                "reached_max_rounds": round_num >= max_rounds and verdict != "ACCEPT",
                "overall_score": data.get("overall_score"),
                "verdict": verdict,
                "next_stage": next_stage,
                "policy_notes": policy_notes,
                "report_md": str(latest_md),
            }
        output_summary["parsed"] = data
    else:
        if not peer_phase:
            _set_codex_track(state, stage_id, number, "failed")
        if review_v2 and stage_id == "06a_first_review":
            state["stages"][stage_id]["status"] = "blocked"
        output_summary["error_message"] = result.error_message
        output_summary["stderr_tail"] = result.stderr[-1500:] if result.stderr else ""
        output_summary["raw_message_tail"] = result.last_message_text[-1500:]
        detail = f": {result.error_message}" if result.error_message else ""
        append_timeline(
            proj_dir,
            "codex",
            stage_id,
            f"Codex 任务 `{args.stage_key}` 异常结束 (exit={result.returncode}){detail}",
        )

    save_state(proj_dir, state)
    print(json.dumps(output_summary, ensure_ascii=False, indent=2))
    return 0 if result.ok else 1


def _render_terminal_monitor(slug: str | None = None, refresh_quota: bool = False) -> str:
    quotas = get_all_quotas(force_refresh=refresh_quota)
    lines = ["=== GC-ARIS 双程序实时监控 ==="]

    cq = quotas["codex"]
    if cq.get("available"):
        p = cq.get("primary") or {}
        s = cq.get("secondary")
        sec_str = f" | 次窗口剩余 {s.get('remaining_percent')}%" if s else ""
        lines.append(
            f"[Codex / ChatGPT] 套餐={cq.get('plan_type')} | {p.get('label')}: 剩余 {p.get('remaining_percent')}% "
            f"(重置 {p.get('resets_at_local')} / {p.get('resets_in')}){sec_str} | Credits={cq.get('credits', {}).get('balance', '0')}"
        )
    else:
        lines.append(f"[Codex / ChatGPT] 暂不可用 ({cq.get('error') or cq.get('source')})")

    aq = quotas["antigravity"]
    if aq.get("available") and aq.get("primary"):
        ap = aq["primary"]
        reset_part = f" (重置 {ap.get('resets_at_local')} / {ap.get('resets_in')})" if ap.get("resets_at_local") else ""
        lines.append(
            f"[Antigravity / Gemini] 来源={aq.get('source')} | {ap.get('label')}: 剩余 {ap.get('remaining_percent')}%{reset_part}"
        )
    else:
        lines.append("[Antigravity / Gemini] 未检测到 agy CLI（安装 `agy` 可自动拉取，或运行 `gcaris quota-set-agy` 同步快照）")

    game = detect_foreground_game_state()
    lines.append(
        f"[桌面提醒检测] {'游戏中(自动免打扰)' if game['is_gaming'] else '桌面正常(可随时提醒)'} "
        f"| 前台={game.get('foreground_process') or '-'} | {game.get('reason')}"
    )

    agy_sessions = list_antigravity_sessions(limit=5)
    codex_sessions = list_associated_codex_sessions(limit=5)
    agy_sum = summarize_harness_state(agy_sessions, "Antigravity / Gemini")
    codex_sum = summarize_harness_state(codex_sessions, "Codex / ChatGPT")
    lines.append("")
    lines.append(f"Harness 1 [Antigravity / Gemini]: 【{agy_sum['state_label']}】 | {agy_sum['headline']}")
    lines.append(f"Harness 2 [Codex / ChatGPT]     : 【{codex_sum['state_label']}】 | {codex_sum['headline']}")

    lines.append("")
    if slug:
        item = get_project_live_status(project_dir_for(slug))
        g = item["gpt_progress"]
        p = item["project"]
        lines.append(f"项目: {p['title']} [{p['slug']}] | 模式={p['mode']} | 当前阶段={p['current_stage']}")
        lines.append(f"GPT 回复进程: 【{g.get('state_label')}】({g.get('state')}) | 动作: {g.get('current_activity')}")
        if g.get("session_id"):
            lines.append(f"关联 Session: {g.get('session_id')} | 更新时间: {g.get('updated_at')}")
        if g.get("gate_note"):
            lines.append(f"闸门提示: {g.get('gate_note')}")
    else:
        projs = list_all_projects()
        if projs:
            lines.append("--- 研究项目状态 ---")
            for item in projs:
                p = item["project"]
                g = item["gpt_progress"]
                lines.append(
                    f"- [{p['slug']}] {p['title']} | 阶段={p['current_stage']} | GPT=【{g.get('state_label')}】 | {g.get('current_activity')}"
                )
        if agy_sessions:
            lines.append("--- 最近 Antigravity 会话 ---")
            for s in agy_sessions[:3]:
                lines.append(
                    f"- 【{s['state_label']}】 {s['title_preview'][:32]} | {s['current_activity']} | {s['updated_at']}"
                )
        if codex_sessions:
            lines.append("--- 最近关联 Codex 会话 ---")
            for s in codex_sessions[:3]:
                lines.append(
                    f"- 【{s['state_label']}】({s['match_scope']}) {s['session_id'][:12]} | {s['current_activity']} | {s['updated_at']}"
                )
    return "\n".join(lines)


def cmd_quota(args: argparse.Namespace) -> int:
    data = get_all_quotas(force_refresh=args.refresh)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def cmd_quota_set_agy(args: argparse.Namespace) -> int:
    snap = save_antigravity_manual_snapshot(
        remaining_percent=args.remaining,
        plan=args.plan or "",
        window_label=args.window or "5小时/周额度",
        resets_at_local=args.reset_at or "",
        model_group=args.model_group or "Gemini",
        note=args.note or "",
    )
    print(json.dumps({"ok": True, "snapshot": snap}, ensure_ascii=False, indent=2))
    return 0


def cmd_monitor(args: argparse.Namespace) -> int:
    if args.pretty:
        print(_render_terminal_monitor(slug=args.slug, refresh_quota=args.refresh_quota))
        return 0
    payload: dict[str, Any] = {
        "quotas": get_all_quotas(force_refresh=args.refresh_quota),
    }
    if args.slug:
        payload["project_status"] = get_project_live_status(project_dir_for(args.slug))
    else:
        payload["projects"] = list_all_projects()
        payload["associated_sessions"] = list_associated_codex_sessions(limit=10)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    import time

    try:
        while True:
            print("\033[2J\033[H", end="")
            print(_render_terminal_monitor(slug=args.slug, refresh_quota=False), flush=True)
            print(f"\n(每 {args.interval}s 自动刷新，按 Ctrl+C 退出)", flush=True)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    if not args.no_auto_launch:
        ensure_harnesses_running("both")
    run_dashboard_server(
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
        enable_notifications=not args.no_notify,
    )
    return 0


def cmd_launch_harnesses(args: argparse.Namespace) -> int:
    res = ensure_harnesses_running(target=args.target, force=args.force)
    print(json.dumps({"results": res, "runtime": get_harnesses_runtime_status()}, ensure_ascii=False, indent=2))
    return 0


def cmd_game_status(_args: argparse.Namespace) -> int:
    print(json.dumps(detect_foreground_game_state(), ensure_ascii=False, indent=2))
    return 0


def cmd_notify_test(args: argparse.Namespace) -> int:
    game = detect_foreground_game_state()
    if not args.force and not game["can_notify"]:
        print(json.dumps({"ok": False, "suppressed": True, "game_state": game}, ensure_ascii=False, indent=2))
        return 0
    res = send_windows_toast(
        "GC-ARIS 双 Harness 监控台",
        "桌面通知已就绪！当 Antigravity 或 Codex 完成回复/等待答复时，将在非游戏状态下提醒你。",
    )
    print(json.dumps({"toast": res, "game_state": game}, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gcaris",
        description="Gemini-Codex ARIS (GC-ARIS) local dual-agent research orchestrator",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check local Codex CLI, login status, and profiles")
    p_doc.set_defaults(func=cmd_doctor)

    p_init = sub.add_parser("init", help="Initialize a new research project")
    p_init.add_argument("slug", help="Short project folder identifier")
    p_init.add_argument("--title", required=True, help="Research title")
    p_init.add_argument("--topic", required=True, help="Research topic and problem statement")
    p_init.add_argument("--mode", choices=["gate", "auto"], default=None)
    p_init.add_argument("--profile", default=None, help="Profile under config/profiles/")
    p_init.add_argument("--constraints", default="", help="Optional constraints")
    p_init.set_defaults(func=cmd_init)

    p_st = sub.add_parser("status", help="Show project state JSON")
    p_st.add_argument("slug")
    p_st.set_defaults(func=cmd_status)

    p_mode = sub.add_parser("set-mode", help="Switch project between gate and auto mode")
    p_mode.add_argument("slug")
    p_mode.add_argument("mode", choices=["gate", "auto"])
    p_mode.set_defaults(func=cmd_set_mode)

    p_mark = sub.add_parser("mark-stage", help="Update stage status and timeline")
    p_mark.add_argument("slug")
    p_mark.add_argument("stage")
    p_mark.add_argument("status", choices=["pending", "in_progress", "done", "blocked"])
    p_mark.add_argument("--actor", default="gemini")
    p_mark.add_argument("--note", default="")
    p_mark.add_argument("--set-current", action="store_true")
    p_mark.add_argument("--next-stage", default="")
    p_mark.set_defaults(func=cmd_mark_stage)

    p_pr = sub.add_parser("render-prompt", help="Render prompt template for a stage")
    p_pr.add_argument("slug")
    p_pr.add_argument(
        "stage_key",
        choices=[*GEMINI_STAGES, *CODEX_STAGES],
    )
    p_pr.add_argument("--extra", default="")
    p_pr.set_defaults(func=cmd_render_prompt)

    p_au = sub.add_parser("audit", help="Run static Evidence-to-Claim & anchor audit")
    p_au.add_argument("slug")
    p_au.set_defaults(func=cmd_audit)

    p_cx = sub.add_parser("codex-run", help="Dispatch a Codex stage via local codex exec")
    p_cx.add_argument("slug")
    p_cx.add_argument("stage_key", choices=list(CODEX_STAGES))
    p_cx.add_argument("--model", default=None)
    p_cx.add_argument("--resume", action="store_true", help="Resume previous Codex session for this stage")
    p_cx.add_argument("--fresh", action="store_true", help="Force a brand-new Codex session")
    p_cx.add_argument("--timeout", type=int, default=None)
    p_cx.add_argument("--extra", default="", help="Extra instructions appended to prompt")
    p_cx.set_defaults(func=cmd_codex_run)

    p_repeat = sub.add_parser("repeat-round", help="Reopen one stage, retaining its previous round")
    p_repeat.add_argument("slug")
    p_repeat.add_argument("stage_id")
    p_repeat.add_argument("--extra", default="", help="Supplementary instructions for this round")
    p_repeat.set_defaults(func=cmd_repeat_round)

    p_q = sub.add_parser("quota", help="Show remaining quotas for Codex/ChatGPT and Antigravity/Gemini")
    p_q.add_argument("--refresh", action="store_true", help="Bypass cache and force refresh")
    p_q.set_defaults(func=cmd_quota)

    p_qset = sub.add_parser("quota-set-agy", help="Save calibrated Antigravity/Gemini quota snapshot")
    p_qset.add_argument("--remaining", type=float, required=True, help="Remaining quota percent (0-100)")
    p_qset.add_argument("--plan", default="", help="Plan name (e.g. Google AI Pro)")
    p_qset.add_argument("--window", default="5小时/周额度", help="Quota window label")
    p_qset.add_argument("--reset-at", default="", help="Local reset time (YYYY-MM-DD HH:MM)")
    p_qset.add_argument("--model-group", default="Gemini", help="Model group name")
    p_qset.add_argument("--note", default="", help="Optional note")
    p_qset.set_defaults(func=cmd_quota_set_agy)

    p_mon = sub.add_parser("monitor", help="Show live GPT reply progress and dual-program quotas")
    p_mon.add_argument("slug", nargs="?", default=None, help="Optional project slug")
    p_mon.add_argument("--pretty", action="store_true", help="Human-readable terminal table")
    p_mon.add_argument("--refresh-quota", action="store_true")
    p_mon.set_defaults(func=cmd_monitor)

    p_watch = sub.add_parser("watch", help="Continuously refresh live GPT progress & quota in terminal")
    p_watch.add_argument("slug", nargs="?", default=None)
    p_watch.add_argument("--interval", type=float, default=2.0)
    p_watch.set_defaults(func=cmd_watch)

    p_dash = sub.add_parser("dashboard", help="Launch local real-time Dual-Harness Web dashboard")
    p_dash.add_argument("--host", default="127.0.0.1")
    p_dash.add_argument("--port", type=int, default=8765)
    p_dash.add_argument("--no-browser", action="store_true")
    p_dash.add_argument("--no-notify", action="store_true", help="Disable background Windows toast notifications")
    p_dash.add_argument("--no-auto-launch", action="store_true", help="Skip auto-launching Antigravity and Codex")
    p_dash.set_defaults(func=cmd_dashboard)

    p_lh = sub.add_parser("launch-harnesses", help="Ensure Antigravity and/or Codex harnesses are running")
    p_lh.add_argument("--target", choices=["both", "antigravity", "codex"], default="both")
    p_lh.add_argument("--force", action="store_true")
    p_lh.set_defaults(func=cmd_launch_harnesses)

    p_gs = sub.add_parser("game-status", help="Check foreground fullscreen game detection status")
    p_gs.set_defaults(func=cmd_game_status)

    p_nt = sub.add_parser("notify-test", help="Send a test Windows toast notification (game-aware)")
    p_nt.add_argument("--force", action="store_true", help="Bypass game-detection for testing")
    p_nt.set_defaults(func=cmd_notify_test)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
