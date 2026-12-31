"""Integration tests for PaperSpine Unified Studio (PaperSpine + Dissolution + GC-ARIS + Visual Studio)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules"))
import unified_cli  # noqa: E402


class UnifiedStudioTests(unittest.TestCase):
    def test_all_five_modules_ready(self) -> None:
        status = unified_cli.collect_status()
        self.assertTrue(status["all_modules_ready"], status)
        for key in (
            "M1_paperspine_core",
            "M2_defensive_dissolution",
            "M3_gc_aris_dual_engine",
            "M4_academic_figure_table",
            "M4_tech_roadmap",
            "M5_codex_collab",
        ):
            self.assertTrue(status["modules"][key]["ready"], key)

    def test_gc_aris_schemas_are_valid_json(self) -> None:
        schema_dir = ROOT / "modules" / "gc_aris" / "schemas"
        schemas = list(schema_dir.glob("*.schema.json"))
        self.assertGreaterEqual(len(schemas), 5)
        for p in schemas:
            payload = json.loads(p.read_text(encoding="utf-8"))
            self.assertIn("type", payload, str(p))

    def test_visual_studio_engines_and_roadmaps_present(self) -> None:
        fig_root = ROOT / "modules" / "visual_studio" / "academic_figure_table"
        for name in (
            "engines/style_core.py",
            "engines/origin_matlab_plots.py",
            "engines/tikz_visio_diagrams.py",
            "engines/three_line_table.py",
            "references/anti_ai_classic_standards.md",
        ):
            self.assertTrue((fig_root / name).is_file(), name)

        rm_root = ROOT / "modules" / "visual_studio" / "tech_roadmap"
        for name in (
            "scripts/render_roadmap.py",
            "references/spec_format.md",
            "references/discipline_router.md",
        ):
            self.assertTrue((rm_root / name).is_file(), name)

    def test_execution_plan_contains_dual_engine_and_dissolution_stages(self) -> None:
        plan = unified_cli.build_execution_plan("nnyfs-fitness", "epidemiology", "gate")
        self.assertEqual(plan["project_slug"], "nnyfs-fitness")
        stage_ids = [s["stage"] for s in plan["stages"]]
        self.assertIn("04_experiments", stage_ids)
        self.assertIn("04b_visuals", stage_ids)
        self.assertIn("05_conclusion_and_dissolution", stage_ids)
        self.assertIn("06b_second_review_consensus", stage_ids)

    def test_codex_prompt_overlay_references_unified_cli(self) -> None:
        text = (ROOT / "src" / "adapters" / "codex" / "prompts" / "paperspine.md").read_text(encoding="utf-8")
        self.assertIn("modules/unified_cli.py", text)
        self.assertIn("CODEX_COLLAB_PROTOCOL.md", text)


if __name__ == "__main__":
    unittest.main()
