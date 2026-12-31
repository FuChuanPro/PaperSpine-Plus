"""Tests for defensive_dissolution_check.py."""

from __future__ import annotations

import json
import sys
import unittest
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "scripts"))
from defensive_dissolution_check import (
    compare_to_markdown,
    detect_language,
    scan_defensive_patterns,
    scan_to_markdown,
    verify_dissolution_invariants,
)


class DefensiveDissolutionCheckTests(unittest.TestCase):
    def test_detect_language(self) -> None:
        self.assertEqual(detect_language("Movement composition was associated with endurance."), "en")
        self.assertEqual(detect_language("本文提出了多物理专家融合与环境约束下的台风短时预测方法。"), "zh")

    def test_scan_english_epidemiology_defensive_patterns(self) -> None:
        sample = (
            "Movement composition was associated with endurance, but its contribution to the income "
            "difference remains uncertain.\n"
            "The estimated income gap narrowed after accounting for daily movement, but the data were "
            "also compatible with no change.\n"
            "These comparisons, added after the primary analysis, address income differences in movement only.\n"
            "Their similar predictions cannot establish that children from different income groups would "
            "respond equally to an intervention.\n"
            "Both surveys yielded intervals spanning zero for all four behaviours.\n"
        )
        report = scan_defensive_patterns(sample, venue="epidemiology")
        self.assertEqual(report.lang, "en")
        self.assertGreaterEqual(report.total_hits, 5)
        self.assertGreater(report.category_counts["D1_audit_leakage"], 0)
        self.assertGreater(report.category_counts["D2_ritual_disclaimer"], 0)
        self.assertGreater(report.category_counts["D3_null_first_self_undermining"], 0)
        md = scan_to_markdown(report)
        self.assertIn("Defensive-Writing Dissolution Diagnostic Scan", md)

    def test_scan_chinese_thesis_defensive_patterns(self) -> None:
        sample = (
            "这里统计的是实验所用本地资料与相应案例的匹配情况，不能据此推断GFS业务系统的实际预报发布率。\n"
            "修正后的终点仍位于实际中心西南侧，表明该次修正只消除了部分偏差。\n"
            "以资料齐全且不含显式关系特征的配置为参照，平均改进仅为0.97 km。\n"
            "表5-7中的各上限仅用于展示选择变化，未赋予这些像素数实际业务限值的含义。\n"
        )
        report = scan_defensive_patterns(sample, venue="thesis_zh")
        self.assertEqual(report.lang, "zh")
        self.assertGreaterEqual(report.total_hits, 5)
        self.assertGreater(report.category_counts["D1_audit_leakage"], 0)
        self.assertGreater(report.category_counts["D2_ritual_disclaimer"], 0)
        self.assertGreater(report.category_counts["D3_null_first_self_undermining"], 0)

    def test_compare_passes_when_numbers_preserved_and_hedging_dissolved(self) -> None:
        orig = (
            "The estimated endurance difference fell from 55.5 to 40.2 s after adjustment for 24-hour movement. "
            "The paired reduction was 15.3 s (95% CI -6.2 to 36.7, p = 0.108). "
            "Replacing 10 min/day of sedentary time with MVPA predicted 18.7 s longer endurance "
            "(95% CI 7.3 to 30.2). Movement composition was associated with endurance, "
            "but its contribution to the income difference remains uncertain."
        )
        rev = (
            "Accounting for 24-hour movement composition attenuated the estimated 55.5 s income "
            "endurance gap to 40.2 s (paired reduction 15.3 s; 95% CI -6.2 to 36.7, p = 0.108). "
            "At the low-income compositional centre, reallocating 10 min/day from sedentary time to "
            "MVPA predicted 18.7 s longer treadmill endurance (95% CI 7.3 to 30.2), highlighting a "
            "modifiable behavioural target alongside broader socioeconomic determinants."
        )
        cmp = verify_dissolution_invariants(orig, rev, venue="epidemiology")
        self.assertTrue(cmp.invariants_ok)
        self.assertEqual(cmp.novel_numbers, [])
        self.assertEqual(cmp.inflation_flags, [])
        self.assertGreater(cmp.hits_reduced, 0)
        md = compare_to_markdown(cmp)
        self.assertIn("**PASS**", md)

    def test_compare_blocks_fabricated_number(self) -> None:
        orig = "Predicted endurance was 18.7 s longer (95% CI 7.3 to 30.2)."
        rev = "Predicted endurance was 21.4 s longer (95% CI 7.3 to 30.2)."
        cmp = verify_dissolution_invariants(orig, rev, venue="epidemiology")
        self.assertFalse(cmp.invariants_ok)
        self.assertIn("21.4", cmp.novel_numbers)

    def test_compare_blocks_causal_and_significance_inflation(self) -> None:
        orig = (
            "The paired reduction was 15.3 s (95% CI -6.2 to 36.7, p = 0.108). "
            "Intervals included zero."
        )
        rev = (
            "The paired reduction was 15.3 s (95% CI -6.2 to 36.7, p = 0.108), which proved that "
            "movement caused a statistically significant reduction in the income gap."
        )
        cmp = verify_dissolution_invariants(orig, rev, venue="epidemiology")
        self.assertFalse(cmp.invariants_ok)
        self.assertGreaterEqual(len(cmp.inflation_flags), 2)

    def test_json_serialization(self) -> None:
        report = scan_defensive_patterns("This remains uncertain.", venue="general")
        payload = json.loads(json.dumps(asdict(report)))
        self.assertEqual(payload["total_hits"], 1)


if __name__ == "__main__":
    unittest.main()
