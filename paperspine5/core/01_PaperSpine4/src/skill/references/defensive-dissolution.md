# Defensive-Writing Dissolution (防御性消解)

Strict internal verification and AI-assisted auditing often leak into
reader-facing prose as **over-defensive, audit-style writing**: manuscripts
that repeatedly undercut their own estimates, append ritual disclaimers after
every result, lead with null or underpowered caveats, and end abstracts or
conclusions on timid notes.

**Defensive-Writing Dissolution** upgrades [assertive-scientific-writing.md](assertive-scientific-writing.md)
from general principles into an operational, bilingual (English / Chinese),
venue-calibrated revision protocol backed by deterministic invariant checks.

## Core Red Lines (Never Violate)

1. **Zero Data Tampering**: Never alter, round inconsistently, omit, or invent
   any numerical estimate, confidence interval, p-value, sample size, parameter
   count, or table entry.
2. **Zero Statistical or Causal Inflation**: Never convert a cross-sectional
   association into a causal claim (`caused`, `proved mediation`), and never
   relabel a non-significant estimate (`p > 0.05` or CI spanning zero) as
   "statistically significant".
3. **Consolidate Rather Than Erase Genuine Limits**: Keep every limitation that
   materially changes inference or generalizability, but place it once in its
   proper structural home (a focused *Limitations* subsection or *Discussion*
   scope paragraph) instead of repeating it after every table or figure.

## Six Over-Defensive Pathologies (D1–D6)

| Code | Pathology | Typical English Signals | Typical Chinese Signals | Dissolution Move |
| --- | --- | --- | --- | --- |
| **D1** | **Audit-Trail & Workflow Leakage** | `added after the primary analysis`, `within the supplied materials`, `only reflects this constructed set` | `仅用于展示选择变化`, `不能代替对原始记录真实性的核实`, `这里统计的是实验所用本地资料` | Delete internal execution diary prose; state the scientific purpose directly. |
| **D2** | **Ritual / Common-Sense Disclaimers** | `cannot establish that ... would respond equally`, `cannot be interpreted as a probability of` | `不能据此推断……实际发布率`, `不能将保留比例解释为模型准确率` | Delete self-evident statistical truisms; preserve only domain-specific caveats. |
| **D3** | **Null-First / Self-Undermining Framing** | Ending Abstract/Conclusions with `remains uncertain`; repeating `intervals included zero` across consecutive sentences | `仅消除了部分偏差`, `未显示具有优势`, `尚不足以认定`, `平均改进仅为` | Lead with the substantiated primary finding and magnitude; frame uncertainty with estimation language (point estimate + precision). |
| **D4** | **Premature Cold-Watering** | Immediately following a headline finding in Results or Discussion opening with `compatible with a small widening` | 刚展示实验增益即紧接 `但尚不能据此判断……` | Let the finding land cleanly; separate result reporting from consolidated methodological scope in Discussion/Limitations. |
| **D5** | **Stacked Hedging & Deflationary Quantifiers** | `may potentially suggest`, `only modest`, `merely`, `appears to possibly indicate` | `可能在一定程度上略微提示`, `仅为`, `只消除了部分` | Replace stacked hedges with a single accurately calibrated verb (`was associated with`, `reduced`, `predicted`, `attenuated`). |
| **D6** | **Venue-Tone Mismatch** | Writing a paediatric/public-health paper like a nervous methods audit; writing an engineering paper with apologetic baseline comparisons | 将轻量化优势写成“低于重型基线”，将形式化验证写成“仅验证表格逻辑” | Calibrate framing, Strengths/Limitations balance, and policy/engineering takeaways to the target venue profile. |

## Venue-Tone Calibration Profiles

- **`epidemiology` (BMJ / JECH / Child Care Health Dev / IJBNPA / Pediatric Obesity)**:
  Use estimation-focused reporting (point estimates + CIs as continuous evidence),
  highlight clinically/policy-actionable findings in Abstract Conclusions and Key
  Messages, and balance Strengths against focused Limitations.
- **`engineering` (IEEE / RSE / Information Fusion / CVPR)**:
  Reframe lightweight architectures, background suppression, and zero-retraining
  adaptation as engineering Pareto advantages; elevate formal verification as
  trustworthy-AI safeguards.
- **`thesis_zh` (中文博士学位论文 / CCF-T1 / CSCD)**:
  Remove repetitive section-end disclaimers; consolidate scope once in Chapter
  Discussion; frame Outlook as a forward-looking research roadmap.
- **`general` (Nature / Science / PNAS)**:
  Lead every section with the decisive scientific contrast and reserve technical
  edge cases for Methods and Supplementary Information.

## Five-Step Dissolution Workflow

1. Run `python scripts/defensive_dissolution_check.py --scan <manuscript> --venue <profile> --markdown`.
2. Lock all numbers, CIs, p-values, sample sizes, citations, and inference-changing limits.
3. Delete D1/D2 leakage, reframe D3/D5 into active estimation prose, and relocate D4 into consolidated Limitations.
4. Run `python scripts/defensive_dissolution_check.py --compare <original> <revised> --venue <profile> --markdown` to enforce zero numeric fabrication and zero causal/significance inflation.
5. Hand both versions and the dissolution report to `paper-spine-review` for independent audit.
