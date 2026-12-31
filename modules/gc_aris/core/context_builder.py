"""Stage prompt rendering and context assembly for GC-ARIS v2.0 (Gemini + Codex)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config_loader import PROMPTS_DIR, load_pipeline_config, load_profile
from .state_manager import load_state

ANTI_DEFENSIVENESS_CHARTER = """## 【GC-ARIS v2.0 硬性宪章：反过度防御性写作与积极建构铁律（双端必须严守）】
1. **严谨服务于创新，而非绞杀创新**：绝不允许为了追求“绝对无懈可击的防御”，把有价值的理论洞见层层退缩成空洞的“一切皆未证实 / 开放描述 / 暂无明确结论”。
2. **禁止得出与核心观点相抵触、消极软弱的自我否定结论**：摘要、引言与结论必须自信、清晰、旗帜鲜明地提炼研究发现与理论贡献，严禁在正文中不断自我矮化或自我推翻。
3. **正确范式 = “锐利积极的核心主张” + “精准克制的边界说明”**：数据边界与方法局限集中、客观地写入专门的 Limitations 小节，绝不让防御性免责声明稀释全文核心论证。
4. **建设性修复原则**：审稿或质检发现概念、计算或证据漏洞时，必须同步提供“在不牺牲核心创新锋芒的前提下补强论证”的可执行修复方案。"""

ZH_REPORT_RULE = """## 【英文创作全程“每步详细中文汇报”规范】
凡本步骤产出英文内容或推进英文论文任务，完成后**必须向用户输出一份详尽的中文工作汇报**（禁止用两三行极简摘要敷衍），至少包含：
1. 本步具体产出清单与核心改动；
2. 关键新发现、核心数据指标与论证逻辑推进；
3. 方法、视角与期刊风格取舍理由；
4. 现存短板与待用户拍板事项；
5. 下一步具体执行计划。"""

DUAL_REPORT_RULE = """## 【每轮报告双格式标配契约（`.md` 说明版 + `.xlsx` 条目版）】
本轮阶段交付必须同步产出两份配套文件：
- **`.md` 说明版**：完整呈现逻辑脉络、双端互评讨论、取舍理由与下一步建议；
- **`.xlsx` 条目版**：按结构化工作表拆解全部条目，便于用户逐条筛选、批注「保留 / 剔除 / 加跑一轮」。"""


def _read_truncated(path: Path, max_chars: int = 18000) -> str:
    if not path.exists():
        return f"（文件尚未生成：`{path.as_posix()}`）"
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n... [已截断，完整内容请直接读取文件 `{path.as_posix()}`] ..."


def _format_journal_targets(state: dict[str, Any]) -> str:
    targets = state.get("journal_targets") or []
    active = str(state.get("active_journal") or "").strip()
    if not targets:
        return "（尚未锚定目标期刊；请先完成 `01b_journal_anchor` 锚定 1–3 本具体目标期刊。）"
    lines: list[str] = []
    for idx, j in enumerate(targets, start=1):
        if not isinstance(j, dict):
            continue
        name = str(j.get("name") or f"目标刊 {idx}")
        is_act = bool(j.get("active")) or (active and active == name)
        tag = "【当前主投激活】" if is_act else "【备选梯队】"
        tier = str(j.get("tier") or "")
        wl = str(j.get("word_limit") or "")
        cite = str(j.get("citation_style") or "")
        focus = str(j.get("style_focus") or "")
        lines.append(f"{idx}. {tag} **{name}** | 级别: {tier or '未注'} | 字数: {wl or '未注'} | 引文: {cite or '未注'} | 风格焦点: {focus or '未注'}")
    return "\n".join(lines) if lines else "（目标期刊字段为空）"


def _render_template(template_text: str, mapping: dict[str, str]) -> str:
    out = template_text
    for key, val in mapping.items():
        out = out.replace(f"{{{{{key}}}}}", val)
    return out


def build_stage_prompt(
    project_dir: Path,
    stage_key: str,
    extra_instructions: str = "",
) -> str:
    """Render stage prompt with project state, discipline profile, v2.0 charters, and upstream artifacts."""
    state = load_state(project_dir)
    pipeline = load_pipeline_config()
    profile = load_profile(state["profile"])
    review_cfg = pipeline.get("review_loop", {})

    prompt_map = {
        "01_proposal": "01_proposal_gemini.md",
        "01b_journal_anchor": "01b_journal_anchor_gemini.md",
        "data_gemini": "02_data_gemini.md",
        "data_codex": "02_data_codex.md",
        "03_draft": "03_draft_gemini.md",
        "experiments": "04_experiments_codex.md",
        "05_conclusion": "05_conclusion_gemini.md",
        "first_review": "06a_first_review_codex.md",
        "second_review_gemini": "06b_second_review_editor_gemini.md",
        "second_review_codex": "06b_second_review_editor_codex.md",
        "review": "06_review_codex.md",
    }
    if stage_key not in prompt_map:
        raise ValueError(f"Unknown stage_key '{stage_key}'. Choices: {sorted(prompt_map)}")

    template_path = PROMPTS_DIR / prompt_map[stage_key]
    template_text = template_path.read_text(encoding="utf-8")

    data_round = int(state.get("data_round") or 1)
    first_rev_dir = project_dir / "06_review" / "first_review"
    first_rev_candidates = sorted(first_rev_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True) if first_rev_dir.exists() else []
    latest_first_rev = first_rev_candidates[0] if first_rev_candidates else (project_dir / "06_review" / "latest_review.md")

    latest_review_md = project_dir / "06_review" / "latest_review.md"
    latest_review_text = (
        _read_truncated(latest_review_md, 10000)
        if latest_review_md.exists()
        else "（这是首轮执行，尚无历史审稿意见。）"
    )

    static_audit_path = project_dir / "06_review" / "latest_static_audit.json"
    static_audit_text = (
        _read_truncated(static_audit_path, 6000)
        if static_audit_path.exists()
        else "（尚无静态预检报告。）"
    )

    journal_card_md = project_dir / "01b_journal_anchor" / "journal_targets.md"

    mapping: dict[str, str] = {
        "PROJECT_DIR": project_dir.as_posix(),
        "PROJECT_SLUG": state["slug"],
        "PROJECT_TITLE": state["title"],
        "PROJECT_TOPIC": state["topic"],
        "PROJECT_CONSTRAINTS": state.get("constraints") or "无特殊约束",
        "PROFILE_NAME": state["profile"],
        "PROFILE_DISPLAY_NAME": profile.get("display_name", state["profile"]),
        "DISCIPLINE_RULES": profile.get("discipline_rules", "").strip(),
        "EXPERIMENT_STANDARDS": profile.get("experiment_standards", "").strip(),
        "REVIEW_RUBRIC_FOCUS": profile.get("review_rubric_focus", "").strip(),
        "DATA_ROUND": str(data_round),
        "JOURNAL_TARGETS_SUMMARY": _format_journal_targets(state),
        "JOURNAL_CARD_EXCERPT": _read_truncated(journal_card_md, 8000),
        "ANTI_DEFENSIVENESS_CHARTER": ANTI_DEFENSIVENESS_CHARTER,
        "ZH_REPORT_RULE": ZH_REPORT_RULE,
        "DUAL_REPORT_RULE": DUAL_REPORT_RULE,
        "REVIEW_ROUND": str(int(state.get("review_round", 0)) + (1 if stage_key in ("review", "first_review", "second_review_codex") else 0)),
        "PASS_SCORE": str(review_cfg.get("pass_score", 7.5)),
        "MIN_DIM_SCORE": str(review_cfg.get("min_dimension_score", 6.5)),
        "PROPOSAL_EXCERPT": _read_truncated(project_dir / "01_proposal" / "proposal.md", 12000),
        "DATA_REQUIREMENTS_EXCERPT": _read_truncated(
            project_dir / "01_proposal" / "data_requirements.md", 8000
        ),
        "EXPERIMENT_PROTOCOL_EXCERPT": _read_truncated(
            project_dir / "01_proposal" / "experiment_protocol.md", 10000
        ),
        "MERGED_DATA_EXCERPT": _read_truncated(
            project_dir / "02_data" / "merged_data_catalog.md", 10000
        ),
        "DRAFT_EXCERPT": _read_truncated(project_dir / "03_draft" / "draft_current.md", 14000),
        "METRICS_EXCERPT": _read_truncated(project_dir / "04_experiments" / "metrics.json", 12000),
        "EXPERIMENT_REPORT_EXCERPT": _read_truncated(
            project_dir / "04_experiments" / "experiment_report.md", 10000
        ),
        "MANUSCRIPT_EXCERPT": _read_truncated(
            project_dir / "05_conclusion" / "manuscript_current.md", 18000
        ),
        "CLAIMS_LEDGER_EXCERPT": _read_truncated(
            project_dir / "00_meta" / "claims_ledger.jsonl", 8000
        ),
        "FIRST_REVIEW_EXCERPT": _read_truncated(latest_first_rev, 10000),
        "PREVIOUS_REVIEW": latest_review_text,
        "STATIC_AUDIT_REPORT": static_audit_text,
        "EXTRA_INSTRUCTIONS": extra_instructions.strip() or "无额外补充指令。",
    }
    return _render_template(template_text, mapping)
