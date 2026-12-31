#!/usr/bin/env python3
"""PaperSpine Defensive-Writing Dissolution diagnostic & invariant checker.

Standard-library-only checker that:
1. Scans English or Chinese manuscripts for six families of over-defensive,
   audit-style writing (D1-D6) as advisory editing diagnostics.
2. Enforces hard scientific-integrity invariants between original and revised
   texts: numeric fidelity (zero invented numbers / dropped key estimates),
   citation key retention, and anti-inflation checks against illegal causal
   or significance upgrading.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

SUPPORTED_VENUES = ("epidemiology", "engineering", "thesis_zh", "general")

DEFENSIVE_PATTERNS_EN: dict[str, tuple[str, ...]] = {
    "D1_audit_leakage": (
        r"\badded after the primary analysis\b",
        r"\bwithin the supplied materials\b",
        r"\buser-authoritative evidence\b",
        r"\bonly reflects? this constructed set\b",
        r"\bfor audit purposes only\b",
        r"\boffline spreadsheet check\b",
    ),
    "D2_ritual_disclaimer": (
        r"\bcannot establish that .{0,80} would respond equally\b",
        r"\bcannot be interpreted as (?:a |the )?(?:probability|accuracy|rate)\b",
        r"\bshould not be construed as\b",
        r"\bdoes not prove (?:it has |there is )?no effect\b",
        r"\bnot intended to represent actual operational\b",
    ),
    "D3_null_first_self_undermining": (
        r"\bremains? uncertain\b",
        r"\bcompatible with no change\b",
        r"\bcompatible with a small widening\b",
        r"\bintervals? (?:for .{0,40} )?(?:included|spanned|spanning) zero\b",
        r"\b(?:CIs?|confidence intervals?) (?:for .{0,40} )?(?:included|spanned|spanning) zero\b",
        r"\bfailed to show (?:any )?(?:significant )?(?:advantage|benefit|effect)\b",
    ),
    "D4_premature_cold_water": (
        r"\bhowever, (?:this|the data|these findings) (?:cannot|do not|fail to)\b",
        r"\bbut (?:its|the) contribution .{0,40} remains? uncertain\b",
        r"\blimit conclusions about\b",
        r"\bso the data cannot establish\b",
    ),
    "D5_stacked_hedging_deflation": (
        r"\bmay potentially\b",
        r"\bmight possibly\b",
        r"\bappears? to suggest\b",
        r"\bseems? to potentially\b",
        r"\bonly a (?:small|modest|slight|partial)\b",
        r"\bmerely\b",
    ),
}

DEFENSIVE_PATTERNS_ZH: dict[str, tuple[str, ...]] = {
    "D1_audit_leakage": (
        r"这里统计的是实验所用本地资料",
        r"仅用于展示选择变化",
        r"未赋予.{0,20}实际业务限值的含义",
        r"不能代替对原始记录真实性的核实",
        r"原型验证的对象是信息处理逻辑",
        r"只反映这一构造集合的组成",
    ),
    "D2_ritual_disclaimer": (
        r"不能据此推断",
        r"不能将.{0,20}解释为",
        r"不能估计真实任务的",
        r"不能计为新增的独立观测",
        r"不能把.{0,20}直接当作",
    ),
    "D3_null_first_self_undermining": (
        r"只消除了部分偏差",
        r"未显示.{0,20}具有.{0,10}优势",
        r"尚不足以认定",
        r"尚不能据此",
        r"平均改进仅为",
        r"只能说明该具体配置的表现",
    ),
    "D4_premature_cold_water": (
        r"但现有区间尚不足以",
        r"但尚未涉及.{0,25}实际业务",
        r"但仍无法还原.{0,20}全部",
        r"仅凭.{0,20}无法(?:判断|判定|确定|区分|还原)",
    ),
    "D5_stacked_hedging_deflation": (
        r"可能在一定程度上略微",
        r"仅为\d+(?:\.\d+)?",
        r"仅用于考察",
        r"十分有限",
    ),
}

# Causal / significance inflation detectors (hard guard on cross-sectional or uncertain claims)
CAUSAL_INFLATION_PATTERNS = (
    r"\bproved? that\b",
    r"\bproves? (?:a )?causal\b",
    r"\bdefinitively caused\b",
    r"\bestablished causal mediation\b",
    r"证明了因果",
    r"证实了因果中介",
)

SIGNIFICANCE_INFLATION_PATTERNS = (
    r"\bstatistically significant reduction\b",
    r"\bsignificantly narrowed the income gap\b",
    r"统计显著地缩小了收入差距",
)

NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])[-−]?\d+(?:,\d{3})*(?:\.\d+)?%?")
CITATION_BRACKET_RE = re.compile(r"\[\d+(?:[\-–,]\d+)*\]")
CITATION_TEX_RE = re.compile(r"\\cite[a-z]*\{([^}]+)\}")


@dataclass
class DefensiveMatch:
    line: int
    category: str
    matched_text: str
    excerpt: str


@dataclass
class DefensiveScanReport:
    path: str
    lang: str
    venue: str
    authority: str = "advisory_diagnostic"
    word_or_char_units: int = 0
    total_hits: int = 0
    defensive_density_per_1k: float = 0.0
    category_counts: dict[str, int] = field(default_factory=dict)
    matches: list[DefensiveMatch] = field(default_factory=list)


@dataclass
class DissolutionCompareReport:
    original_path: str
    revised_path: str
    lang: str
    venue: str
    invariants_ok: bool
    authority: str = "hard_invariants_plus_advisory_diagnostics"
    original_hits: int = 0
    revised_hits: int = 0
    hits_reduced: int = 0
    original_density_per_1k: float = 0.0
    revised_density_per_1k: float = 0.0
    novel_numbers: list[str] = field(default_factory=list)
    dropped_numbers: list[str] = field(default_factory=list)
    dropped_citations: list[str] = field(default_factory=list)
    inflation_flags: list[str] = field(default_factory=list)
    advisory_notes: list[str] = field(default_factory=list)


def detect_language(text: str) -> str:
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin_words = len(re.findall(r"[A-Za-z]{2,}", text))
    return "zh" if cjk_count > latin_words else "en"


def _unit_count(text: str, lang: str) -> int:
    if lang == "zh":
        return max(len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", text)), 1)
    return max(len(re.findall(r"\b\w+\b", text)), 1)


def _normalize_number(token: str) -> str:
    return token.replace(",", "").replace("−", "-")


def extract_numbers(text: str) -> set[str]:
    return {_normalize_number(tok) for tok in NUMBER_RE.findall(text)}


def extract_citations(text: str) -> set[str]:
    found: set[str] = set()
    for match in CITATION_BRACKET_RE.findall(text):
        found.add(match)
    for group in CITATION_TEX_RE.findall(text):
        for key in group.split(","):
            cleaned = key.strip()
            if cleaned:
                found.add(cleaned)
    return found


def scan_defensive_patterns(
    text: str,
    lang: str = "auto",
    venue: str = "general",
    path: str = "<memory>",
) -> DefensiveScanReport:
    resolved_lang = detect_language(text) if lang == "auto" else lang
    pool = DEFENSIVE_PATTERNS_ZH if resolved_lang == "zh" else DEFENSIVE_PATTERNS_EN
    matches: list[DefensiveMatch] = []
    category_counts: dict[str, int] = {cat: 0 for cat in pool}

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        for category, patterns in pool.items():
            for pat in patterns:
                for m in re.finditer(pat, line, flags=re.IGNORECASE):
                    start = max(0, m.start() - 35)
                    end = min(len(line), m.end() + 35)
                    matches.append(
                        DefensiveMatch(
                            line=line_no,
                            category=category,
                            matched_text=m.group(0),
                            excerpt=line[start:end],
                        )
                    )
                    category_counts[category] += 1

    units = _unit_count(text, resolved_lang)
    total_hits = len(matches)
    density = round(total_hits / (units / 1000.0), 2)
    return DefensiveScanReport(
        path=path,
        lang=resolved_lang,
        venue=venue,
        word_or_char_units=units,
        total_hits=total_hits,
        defensive_density_per_1k=density,
        category_counts=category_counts,
        matches=matches,
    )


def verify_dissolution_invariants(
    original_text: str,
    revised_text: str,
    lang: str = "auto",
    venue: str = "general",
    original_path: str = "<original>",
    revised_path: str = "<revised>",
    reference_numbers: set[str] | None = None,
) -> DissolutionCompareReport:
    resolved_lang = detect_language(original_text) if lang == "auto" else lang
    orig_scan = scan_defensive_patterns(original_text, lang=resolved_lang, venue=venue, path=original_path)
    rev_scan = scan_defensive_patterns(revised_text, lang=resolved_lang, venue=venue, path=revised_path)

    orig_nums = extract_numbers(original_text)
    rev_nums = extract_numbers(revised_text)
    allowed_nums = set(orig_nums)
    if reference_numbers:
        allowed_nums.update(_normalize_number(n) for n in reference_numbers)

    # Ignore bare single-digit section/list ordinals (1..6) unless negative/decimal/percentage
    def _is_substantive_num(tok: str) -> bool:
        return not (tok.isdigit() and len(tok) == 1 and int(tok) <= 6)

    novel_numbers = sorted(n for n in (rev_nums - allowed_nums) if _is_substantive_num(n))
    dropped_numbers = sorted(n for n in (orig_nums - rev_nums) if _is_substantive_num(n))

    orig_cites = extract_citations(original_text)
    rev_cites = extract_citations(revised_text)
    dropped_citations = sorted(orig_cites - rev_cites)

    inflation_flags: list[str] = []
    for pat in CAUSAL_INFLATION_PATTERNS:
        if re.search(pat, revised_text, flags=re.IGNORECASE) and not re.search(pat, original_text, flags=re.IGNORECASE):
            inflation_flags.append(f"New causal-inflation phrase matched: {pat}")

    orig_had_null_signal = bool(
        re.search(r"included zero|p\s*=\s*0\.[1-9]|p\s*>\s*0\.05|包含零", original_text, flags=re.IGNORECASE)
    )
    if orig_had_null_signal:
        for pat in SIGNIFICANCE_INFLATION_PATTERNS:
            if re.search(pat, revised_text, flags=re.IGNORECASE) and not re.search(pat, original_text, flags=re.IGNORECASE):
                inflation_flags.append(f"Potential significance inflation on non-significant finding: {pat}")

    advisory_notes: list[str] = []
    if dropped_numbers:
        advisory_notes.append(
            "Some original numbers do not appear in the revised excerpt (review whether intentionally consolidated or omitted): "
            + ", ".join(dropped_numbers[:10])
        )
    if rev_scan.total_hits < orig_scan.total_hits:
        advisory_notes.append(
            f"Defensive pattern hits reduced from {orig_scan.total_hits} to {rev_scan.total_hits} "
            f"(density {orig_scan.defensive_density_per_1k} -> {rev_scan.defensive_density_per_1k} per 1k units)."
        )
    elif orig_scan.total_hits == 0:
        advisory_notes.append("No over-defensive patterns detected in original text; clean-text no-op is acceptable.")

    invariants_ok = (len(novel_numbers) == 0) and (len(dropped_citations) == 0) and (len(inflation_flags) == 0)
    return DissolutionCompareReport(
        original_path=original_path,
        revised_path=revised_path,
        lang=resolved_lang,
        venue=venue,
        invariants_ok=invariants_ok,
        original_hits=orig_scan.total_hits,
        revised_hits=rev_scan.total_hits,
        hits_reduced=orig_scan.total_hits - rev_scan.total_hits,
        original_density_per_1k=orig_scan.defensive_density_per_1k,
        revised_density_per_1k=rev_scan.defensive_density_per_1k,
        novel_numbers=novel_numbers,
        dropped_numbers=dropped_numbers,
        dropped_citations=dropped_citations,
        inflation_flags=inflation_flags,
        advisory_notes=advisory_notes,
    )


def scan_to_markdown(report: DefensiveScanReport) -> str:
    lines = [
        "# Defensive-Writing Dissolution Diagnostic Scan",
        "",
        f"- Target file: `{report.path}`",
        f"- Language: `{report.lang}` | Venue profile: `{report.venue}`",
        f"- Authority: `{report.authority}` (contextual revision guide, not a blind blacklist)",
        f"- Defensive hits: **{report.total_hits}** ({report.defensive_density_per_1k} per 1k units)",
        "",
        "## Category Breakdown",
        "",
    ]
    for cat, count in report.category_counts.items():
        lines.append(f"- `{cat}`: {count}")
    lines.extend(["", "## Flagged Passages", ""])
    if not report.matches:
        lines.append("- None")
    else:
        for m in report.matches:
            lines.append(f"- Line {m.line} [`{m.category}`]: `{m.matched_text}` — \"...{m.excerpt}...\"")
    lines.append("")
    return "\n".join(lines)


def compare_to_markdown(report: DissolutionCompareReport) -> str:
    lines = [
        "# Defensive-Writing Dissolution Verification Report",
        "",
        f"- Original: `{report.original_path}`",
        f"- Revised: `{report.revised_path}`",
        f"- Language: `{report.lang}` | Venue profile: `{report.venue}`",
        f"- Hard invariants status: **{'PASS' if report.invariants_ok else 'BLOCKED'}**",
        f"- Defensive hits: {report.original_hits} -> {report.revised_hits} (delta: {-report.hits_reduced:+d})",
        f"- Defensive density (per 1k units): {report.original_density_per_1k} -> {report.revised_density_per_1k}",
        "",
        "## Hard Invariant Checks",
        "",
        f"- Novel / ungrounded numbers: {report.novel_numbers or 'None'}",
        f"- Dropped citations: {report.dropped_citations or 'None'}",
        f"- Causal / significance inflation flags: {report.inflation_flags or 'None'}",
        "",
        "## Advisory Notes",
        "",
    ]
    if report.advisory_notes:
        lines.extend(f"- {note}" for note in report.advisory_notes)
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan manuscripts for over-defensive prose and verify dissolution invariants."
    )
    parser.add_argument("--scan", type=str, help="Path to manuscript text/md/tex file to scan.")
    parser.add_argument("--compare", nargs=2, metavar=("ORIGINAL", "REVISED"), help="Compare original vs revised files.")
    parser.add_argument("--lang", choices=("auto", "en", "zh"), default="auto")
    parser.add_argument("--venue", choices=SUPPORTED_VENUES, default="general")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--markdown", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.scan:
        target = Path(args.scan)
        report = scan_defensive_patterns(
            target.read_text(encoding="utf-8", errors="ignore"),
            lang=args.lang,
            venue=args.venue,
            path=str(target),
        )
        if args.json:
            print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
        else:
            print(scan_to_markdown(report))
        return 0
    if args.compare:
        orig_p, rev_p = Path(args.compare[0]), Path(args.compare[1])
        report = verify_dissolution_invariants(
            orig_p.read_text(encoding="utf-8", errors="ignore"),
            rev_p.read_text(encoding="utf-8", errors="ignore"),
            lang=args.lang,
            venue=args.venue,
            original_path=str(orig_p),
            revised_path=str(rev_p),
        )
        if args.json:
            print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
        else:
            print(compare_to_markdown(report))
        return 0 if report.invariants_ok else 1
    print("Specify either --scan <file> or --compare <original> <revised>.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
