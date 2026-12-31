"""Programmatic Assurance Layer: pre-review checks for anchors, metrics, and claims ledger."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from .config_loader import SCHEMAS_DIR
from .handoff import (
    _CONSENSUS, _ROUND_TAG, _pair, mentions_blueprint, review_files,
    scan_project_v2_artifacts, stage_report,
)
from .state_manager import STAGE_DIRS, is_v2, load_state, stage_round, validate_journal_targets

ANCHOR_PATTERN = re.compile(r"<!--\s*EXP_ANCHOR:\s*([A-Za-z0-9_\-]+)\s*-->")



def validate_review_payload(data: Any, schema_path: Path) -> None:
    """Enforce the exact subset used by the two bundled strict schemas, without dependencies."""
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    def check(value: Any, spec: dict, path: str) -> None:
        kind = spec["type"]
        types = {"object": (dict,), "array": (list,), "string": (str,),
                 "number": (int, float), "boolean": (bool,)}
        if type(value) not in types[kind]:
            raise ValueError(f"{path} 应为 {kind}")
        if "enum" in spec and value not in spec["enum"]:
            raise ValueError(f"{path} 不属于允许的枚举值")
        if kind == "object":
            props = spec["properties"]
            missing = set(spec["required"]) - value.keys()
            extra = value.keys() - props.keys() if spec.get("additionalProperties") is False else set()
            if missing or extra:
                raise ValueError(f"{path} 缺字段 {sorted(missing)}，多余字段 {sorted(extra)}")
            for key in value.keys() & props.keys():
                check(value[key], props[key], f"{path}.{key}")
        elif kind == "array":
            if len(value) < spec.get("minItems", 0):
                raise ValueError(f"{path} 缺少必填条目")
            for i, item in enumerate(value):
                check(item, spec["items"], f"{path}[{i}]")
        elif kind == "string":
            if len(value.strip()) < spec.get("minLength", 0) or not re.search(spec.get("pattern", ""), value):
                raise ValueError(f"{path} 内容为空或格式不符")
        elif kind == "number" and not spec["minimum"] <= value <= spec["maximum"]:
            raise ValueError(f"{path} 分数越界")

    check(data, schema, "$")


_REQUIREMENTS = re.compile(r"详细(?:参数[/／、与和]?)?数据要求|数据(?:采集)?详细要求|详细采集要求|"
                           r"详细参数要求|detailed (?:data|collection) requirements", re.I)
_EXPECTATIONS = re.compile(r"理想化?(?:数据)?(?:趋向|趋势|方向)|理论预期(?:方向|趋势|趋向)?|"
                           r"ideal(?:ized)? (?:data )?(?:trends?|direction)|expected data trends?", re.I)


def _workbook_text(path: str) -> str:
    """Inspect worksheet strings (shared and inline) without Excel, formulas or macros."""
    with zipfile.ZipFile(path) as z:
        members = [m for m in z.infolist() if m.filename in ("xl/sharedStrings.xml", "xl/workbook.xml") or
                   re.fullmatch(r"xl/worksheets/sheet\d+\.xml", m.filename)]
        if sum(m.file_size for m in members) > 32 * 1024 * 1024:
            raise ValueError("蓝图工作表超过静态检查容量")
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = ["".join(t.itertext()) for t in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        parts = []
        names = []
        if "xl/workbook.xml" in z.namelist():
            names = [s.get("name", "") for s in ET.fromstring(z.read("xl/workbook.xml")).iterfind(".//{*}sheet")]
        for member in members:
            if not member.filename.startswith("xl/worksheets/"):
                continue
            sheet = ET.fromstring(z.read(member))
            # Keep a heading beside the data beneath it, even when a worksheet
            # uses two adjacent headers for requirements and expected trends.
            columns, rows = {}, {}
            for cell in sheet.iterfind(".//{*}c"):
                value = cell.findtext("{*}v", "")
                if cell.get("t") == "s":
                    value = shared[int(value)] if value.isdigit() and int(value) < len(shared) else ""
                elif cell.get("t") == "inlineStr":
                    value = "".join(t.text or "" for t in cell.iterfind(".//{*}t"))
                if value.strip():
                    ref = cell.get("r", "")
                    col = ref.rstrip("0123456789")
                    columns.setdefault(col, []).append(value)
                    rows.setdefault(ref[len(col):], []).append(value)
            if columns:
                index = int(re.search(r"sheet(\d+)\.xml", member.filename)[1]) - 1
                if 0 <= index < len(names):
                    parts.append(names[index])
                use_columns = any(len(row) > 1 and any(_REQUIREMENTS.search(v) for v in row)
                                  and any(_EXPECTATIONS.search(v) for v in row) for row in rows.values())
                parts.extend("\n".join(values) for values in (columns if use_columns else rows).values())
        return "\n".join(parts)


def _missing_sections(text: str) -> list[str]:
    # Reject empty headings as well as a bare checklist of the two required titles.
    expected = (("详细数据要求", _REQUIREMENTS), ("理想化数据趋向", _EXPECTATIONS))
    missing = []
    for label, pattern in expected:
        for match in pattern.finditer(text):
            section = re.split(r"\n\s*#{1,6}\s+|" + _REQUIREMENTS.pattern + "|" + _EXPECTATIONS.pattern,
                               text[match.end():], maxsplit=1, flags=re.I)[0]
            if re.search(r"[\u4e00-\u9fffA-Za-z0-9]", section):
                break
        else:
            missing.append(label)
    return missing


def _audit_v2(project: Path, checks: dict, findings: list) -> None:
    try:
        state = load_state(project)
    except (FileNotFoundError, ValueError):
        state = {}
    v2 = is_v2(state)
    if not (v2 or any((project / STAGE_DIRS[s]).is_dir() for s in
                      ("01b_journal_anchor", "06a_first_review", "06b_second_review"))
            or any(p.is_dir() for p in (project / "02_data").glob("round_[0-9]*"))):
        return

    projection = scan_project_v2_artifacts(project, state)
    reports = projection["reports_by_stage"]
    stages = state.get("stages") or {}
    order = list(STAGE_DIRS)
    current = state.get("current_stage")
    position = (order.index(current) if current in order else
                len(order) if current in ("maintenance", "completed") else -1)
    pairs, blueprints = [], []

    def due(sid):
        return v2 and (position > order.index(sid) or
                       (stages.get(sid) or {}).get("status") in ("done", "completed"))

    def fail(code, detail):
        findings.append({"severity": "critical", "code": code, "detail": detail})

    def inspect_pair(sid, number, pair, required=False, *, blueprint=False, check_text=False):
        if not (required or any(pair.values()) or blueprint):
            return
        missing = [ext for ext in ("md", "xlsx") if not pair[ext]]
        label = f"{sid} 第 {number} 轮"
        pairs.append({"stage": sid, "round": number, **pair, "missing": missing, "paired": not missing})
        if missing:
            fail("DUAL_REPORT_MISSING", f"{label} 缺少配套报告 " + "、".join("." + ext for ext in missing))
        if not (check_text or blueprint):
            return
        md = Path(pair["md"]).read_text(encoding="utf-8-sig", errors="replace") if pair["md"] else ""
        if not (blueprint or mentions_blueprint(md)):
            return
        for ext in ("md", "xlsx"):
            reason = ""
            try:
                content = md if ext == "md" else (_workbook_text(pair[ext]) if pair[ext] else "")
            except (OSError, ValueError, ET.ParseError, zipfile.BadZipFile, RuntimeError) as exc:
                content, reason = "", f"（工作簿无法解析，{exc}）"
            missing_sections = _missing_sections(content)
            blueprints.append({"stage": sid, "round": number, "format": ext, "missing": missing_sections})
            if missing_sections:
                fail("INCOMPLETE_DATA_BLUEPRINT", f"{label} .{ext} 缺少有效段落 " + "、".join(missing_sections) + reason)

    card = projection["journal_card_files"]
    if v2 or (project / "01b_journal_anchor").is_dir():
        checks["journal_card"] = {**card, "present": all(card.values())}
        if not all(card.values()):
            fail("MISSING_JOURNAL_CARD", "01b_journal_anchor 缺少目标期刊规范卡说明版或条目版。")
        if due("01b_journal_anchor") or state.get("journal_targets"):
            try:
                validate_journal_targets(state)
            except ValueError as exc:
                fail("INVALID_JOURNAL_TARGETS", str(exc))

    for sid in ("01_proposal", "01b_journal_anchor", "03_draft", "04_experiments", "05_conclusion"):
        if not v2 and sid != "01b_journal_anchor":
            continue
        number = stage_round(state, sid)
        for entry in (state.get("stage_history") or {}).get(sid, []):
            old = entry["round"]
            archive = project / "00_meta" / "round_history" / sid / f"round_{old}"
            if entry.get("archive"):
                inspect_pair(sid, old, stage_report(archive, sid, old), required=True, check_text=sid == "04_experiments")
        inspect_pair(sid, number, reports[sid], required=due(sid) or sid == "01b_journal_anchor",
                     check_text=sid == "04_experiments")

    for row in projection["data_rounds_history"]:
        n = row["round"]
        folder = project / "02_data" / f"round_{n}"
        if not v2 and not folder.is_dir():
            continue
        required = (due("02_data") or n < projection["data_round"] or row["merge_status"] in ("done", "completed")
                    or (folder.is_dir() and not v2))
        inspect_pair("02_data", n, row["reports"], required, blueprint=row["has_simulation_or_manual_blueprint"],
                     check_text=True)
        for engine in ("gemini", "codex"):
            pair = row[engine + "_reports"]
            if any(pair.values()) and ("report" in Path(pair["md"] or pair["xlsx"]).name.lower()
                                       or "报告" in Path(pair["md"] or pair["xlsx"]).name):
                inspect_pair("02_data/" + engine + "_batch", n, pair, check_text=True)

    for sid in ("06a_first_review", "06b_second_review"):
        folder = project / STAGE_DIRS[sid]
        current_number = stage_round(state, sid)
        rounds = {current_number}
        for item in folder.glob("*"):
            tag = _ROUND_TAG.search(item.stem)
            if tag and int(tag[1]) > 0:
                rounds.add(int(tag[1]))
        rounds.update(entry["round"] for entry in (state.get("stage_history") or {}).get(sid, []))
        for n in sorted(rounds):
            files = review_files(project, sid, n)
            required = n < current_number or due(sid)
            if sid == "06a_first_review":
                inspect_pair(sid, n, _pair(files, f"first_review_rigor_r{n}"), required or bool(files))
            else:
                consensus = [p for p in files if _CONSENSUS.search(p.stem)]
                # Independent editor notes are inputs to the paired consensus, not a consensus themselves.
                if not consensus:
                    consensus = [p for p in files if not re.search("gemini|codex|gpt", p.stem, re.I)]
                inspect_pair(sid, n, _pair(consensus, f"consensus_r{n}"), required)
                codex = [p for p in files if p.stem == f"codex_editor_r{n}"]
                if codex:
                    inspect_pair(sid + "/codex", n, _pair(codex), required=True)
            for path in files:
                if path.suffix.lower() != ".json":
                    continue
                if path.stem.startswith("first_review_rigor"):
                    schema = "first_review_rigor.schema.json"
                elif re.match(r"(codex|gemini)_editor", path.stem):
                    schema = "second_review_editorial.schema.json"
                else:
                    continue
                try:
                    validate_review_payload(json.loads(path.read_text(encoding="utf-8-sig")), SCHEMAS_DIR / schema)
                except (OSError, ValueError) as exc:
                    fail("INVALID_REVIEW_JSON", f"{path.name} 审稿结构异常，{exc}")

    checks["dual_report_pairing"] = {"passed": all(p["paired"] for p in pairs), "pairs": pairs}
    checks["simulation_or_manual_blueprint"] = {
        "passed": not any(item["missing"] for item in blueprints), "reports": blueprints,
    }


def run_static_audit(project_dir: Path) -> dict[str, Any]:
    """Run deterministic checks before sending a manuscript to Codex for adversarial review."""
    findings: list[dict[str, str]] = []
    checks: dict[str, Any] = {}

    required_files = [
        "01_proposal/proposal.md",
        "02_data/merged_data_catalog.md",
        "03_draft/draft_current.md",
        "04_experiments/metrics.json",
        "05_conclusion/manuscript_current.md",
        "00_meta/claims_ledger.jsonl",
    ]
    missing_files = [rel for rel in required_files if not (project_dir / rel).exists()]
    checks["missing_required_files"] = missing_files
    for rel in missing_files:
        findings.append(
            {
                "severity": "critical",
                "code": "MISSING_ARTIFACT",
                "detail": f"缺少必要阶段产物: {rel}",
            }
        )

    # 1. Check unresolved EXP_ANCHOR placeholders in final manuscript
    manuscript_path = project_dir / "05_conclusion" / "manuscript_current.md"
    unresolved_anchors: list[str] = []
    if manuscript_path.exists():
        ms_text = manuscript_path.read_text(encoding="utf-8", errors="replace")
        unresolved_anchors = ANCHOR_PATTERN.findall(ms_text)
        checks["manuscript_char_count"] = len(ms_text)
        if unresolved_anchors:
            findings.append(
                {
                    "severity": "critical",
                    "code": "UNRESOLVED_EXP_ANCHOR",
                    "detail": f"终稿中仍存在未回填的实验锚点: {unresolved_anchors}",
                }
            )
    checks["unresolved_anchors"] = unresolved_anchors

    # 2. Validate metrics.json is valid JSON and non-empty
    metrics_path = project_dir / "04_experiments" / "metrics.json"
    metrics_valid = False
    if metrics_path.exists():
        try:
            data = json.loads(metrics_path.read_text(encoding="utf-8"))
            metrics_valid = bool(data)
            if not metrics_valid:
                findings.append(
                    {
                        "severity": "critical",
                        "code": "EMPTY_METRICS",
                        "detail": "04_experiments/metrics.json 为空，缺少实测指标。",
                    }
                )
        except json.JSONDecodeError as exc:
            findings.append(
                {
                    "severity": "critical",
                    "code": "INVALID_METRICS_JSON",
                    "detail": f"04_experiments/metrics.json 不是合法 JSON: {exc}",
                }
            )
    checks["metrics_valid"] = metrics_valid

    # 3. Check logs directory has at least one log file
    logs_dir = project_dir / "04_experiments" / "logs"
    log_files = [p.name for p in logs_dir.glob("*") if p.is_file()] if logs_dir.exists() else []
    checks["experiment_log_count"] = len(log_files)
    if not log_files:
        findings.append(
            {
                "severity": "major",
                "code": "MISSING_EXPERIMENT_LOGS",
                "detail": "04_experiments/logs/ 中没有原始实验运行日志，可审计性不足。",
            }
        )

    # 4. Validate claims_ledger.jsonl entries and verify referenced evidence files exist
    claims_path = project_dir / "00_meta" / "claims_ledger.jsonl"
    valid_claims = 0
    broken_evidence_refs: list[str] = []
    if claims_path.exists():
        for idx, line in enumerate(
            claims_path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
        ):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                entry = json.loads(stripped)
            except json.JSONDecodeError as exc:
                findings.append(
                    {
                        "severity": "major",
                        "code": "INVALID_CLAIM_JSONL",
                        "detail": f"claims_ledger.jsonl 第 {idx} 行 JSON 解析失败: {exc}",
                    }
                )
                continue
            valid_claims += 1
            ev_path = entry.get("evidence_path")
            if isinstance(ev_path, str) and ev_path.strip():
                candidate = project_dir / ev_path
                if not candidate.exists():
                    broken_evidence_refs.append(f"L{idx}:{ev_path}")
    checks["claims_count"] = valid_claims
    checks["broken_evidence_refs"] = broken_evidence_refs
    if valid_claims == 0:
        findings.append(
            {
                "severity": "major",
                "code": "EMPTY_CLAIMS_LEDGER",
                "detail": "00_meta/claims_ledger.jsonl 尚无任何 Evidence-to-Claim 映射记录。",
            }
        )
    if broken_evidence_refs:
        findings.append(
            {
                "severity": "critical",
                "code": "BROKEN_EVIDENCE_PATH",
                "detail": f"claims_ledger.jsonl 引用了不存在的证据文件: {broken_evidence_refs}",
            }
        )

    _audit_v2(project_dir, checks, findings)
    passed = not any(f["severity"] == "critical" for f in findings)
    report = {
        "passed": passed,
        "critical_count": sum(1 for f in findings if f["severity"] == "critical"),
        "major_count": sum(1 for f in findings if f["severity"] == "major"),
        "checks": checks,
        "findings": findings,
    }

    out_path = project_dir / "06_review" / "latest_static_audit.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
