#!/usr/bin/env python3
"""Unified CLI control tower for PaperSpine Unified Studio.

Connects:
- M1: PaperSpine Core (src/skill + dist/)
- M2: Defensive-Writing Dissolution (src/scripts/defensive_dissolution_check.py)
- M3: GC-ARIS Dual-Engine Gemini + Codex Orchestrator (modules/gc_aris/core/cli.py)
- M4: Classic Visual & Tech Roadmap Studio (modules/visual_studio/)
- M5: Codex Collaboration Layer (modules/codex_collab/)

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DISSOLVE_SCRIPT = REPO_ROOT / "src" / "scripts" / "defensive_dissolution_check.py"
ARIS_CLI = REPO_ROOT / "modules" / "gc_aris" / "core" / "cli.py"
ROADMAP_SCRIPT = REPO_ROOT / "modules" / "visual_studio" / "tech_roadmap" / "scripts" / "render_roadmap.py"
FIGURE_ENGINES = REPO_ROOT / "modules" / "visual_studio" / "academic_figure_table" / "engines"


def collect_status() -> dict[str, object]:
    codex_bin = shutil.which("codex")
    modules = {
        "M1_paperspine_core": {
            "ready": (REPO_ROOT / "src" / "skill" / "SKILL.md").is_file(),
            "path": "src/skill/SKILL.md",
        },
        "M2_defensive_dissolution": {
            "ready": DISSOLVE_SCRIPT.is_file()
            and (REPO_ROOT / "src" / "skill" / "references" / "defensive-dissolution.md").is_file(),
            "script": "src/scripts/defensive_dissolution_check.py",
            "playbook": "src/skill/references/defensive-dissolution.md",
        },
        "M3_gc_aris_dual_engine": {
            "ready": ARIS_CLI.is_file()
            and (REPO_ROOT / "modules" / "gc_aris" / "config" / "pipeline.yaml").is_file(),
            "cli": "modules/gc_aris/core/cli.py",
            "mcp_server": "modules/gc_aris/mcp/codex_partner_mcp.py",
        },
        "M4_academic_figure_table": {
            "ready": (FIGURE_ENGINES / "origin_matlab_plots.py").is_file()
            and (FIGURE_ENGINES / "tikz_visio_diagrams.py").is_file()
            and (FIGURE_ENGINES / "three_line_table.py").is_file(),
            "engines_dir": "modules/visual_studio/academic_figure_table/engines",
        },
        "M4_tech_roadmap": {
            "ready": ROADMAP_SCRIPT.is_file(),
            "script": "modules/visual_studio/tech_roadmap/scripts/render_roadmap.py",
        },
        "M5_codex_collab": {
            "ready": (REPO_ROOT / "modules" / "codex_collab" / "CODEX_COLLAB_PROTOCOL.md").is_file(),
            "codex_cli_detected": bool(codex_bin),
            "protocol": "modules/codex_collab/CODEX_COLLAB_PROTOCOL.md",
        },
    }
    return {
        "suite": "PaperSpine Unified Studio",
        "all_modules_ready": all(
            bool(info["ready"]) for info in modules.values()
        ),
        "modules": modules,
    }


def build_execution_plan(slug: str, venue: str, mode: str) -> dict[str, object]:
    return {
        "project_slug": slug,
        "venue_profile": venue,
        "mode": mode,
        "stages": [
            {"stage": "01_proposal", "owner": "gemini", "module": "M3_gc_aris", "output": "01_proposal/proposal.md"},
            {"stage": "01b_journal_anchor", "owner": "gemini", "module": "M3_gc_aris", "output": "01b_journal_anchor/journal_targets.md"},
            {"stage": "02_data", "owner": "dual(gemini+codex)", "module": "M3_gc_aris", "sandbox": "workspace-write"},
            {"stage": "03_draft", "owner": "gemini", "module": "M1_paperspine_followwriting", "output": "03_draft/draft_current.md"},
            {"stage": "04_experiments", "owner": "codex", "module": "M3_gc_aris", "sandbox": "workspace-write", "output": "04_experiments/metrics.json"},
            {"stage": "04b_visuals", "owner": "gemini", "module": "M4_visual_studio", "engines": ["origin_matlab_plots", "tikz_visio_diagrams", "three_line_table", "tech_roadmap"]},
            {"stage": "05_conclusion_and_dissolution", "owner": "gemini", "module": "M2_defensive_dissolution", "gate": f"defensive_dissolution_check.py --compare --venue {venue}"},
            {"stage": "06a_first_review", "owner": "codex", "module": "M3_gc_aris", "sandbox": "read-only"},
            {"stage": "06b_second_review_consensus", "owner": "dual(gemini+codex)", "module": "M3_gc_aris+M2_dissolution", "sandbox": "read-only"},
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="unified_cli",
        description="PaperSpine Unified Studio control tower (PaperSpine + Dissolution + GC-ARIS + Visual Studio).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Inspect readiness of all 5 unified modules.")
    p_status.add_argument("--json", action="store_true")

    p_plan = sub.add_parser("plan", help="Generate a Gemini+Codex execution plan across all modules.")
    p_plan.add_argument("--slug", required=True)
    p_plan.add_argument("--venue", choices=("epidemiology", "engineering", "thesis_zh", "general"), default="general")
    p_plan.add_argument("--mode", choices=("gate", "auto"), default="gate")

    sub.add_parser("dissolve", help="Run Defensive-Writing Dissolution scanner/checker.", add_help=False)
    sub.add_parser("aris", help="Delegate command to GC-ARIS CLI.", add_help=False)
    sub.add_parser("roadmap", help="Delegate command to Tech Roadmap renderer.", add_help=False)

    args, rest = parser.parse_known_args(argv)

    if args.command == "status":
        payload = collect_status()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"=== {payload['suite']} ===")
            print(f"All modules ready: {payload['all_modules_ready']}")
            for name, info in payload["modules"].items():
                mark = "READY" if info["ready"] else "MISSING"
                print(f"  [{mark}] {name}")
        return 0 if payload["all_modules_ready"] else 1

    if args.command == "plan":
        print(json.dumps(build_execution_plan(args.slug, args.venue, args.mode), ensure_ascii=False, indent=2))
        return 0

    if args.command == "dissolve":
        return subprocess.call([sys.executable, str(DISSOLVE_SCRIPT), *rest])
    if args.command == "aris":
        return subprocess.call([sys.executable, str(ARIS_CLI), *rest])
    if args.command == "roadmap":
        return subprocess.call([sys.executable, str(ROADMAP_SCRIPT), *rest])
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
