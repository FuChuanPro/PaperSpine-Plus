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
| **D1** | **Audit-Trail & Workflow Leakage** | `added after the primary analysis`, `within the supplied materials`, `only reflects this constructed set`, `audit-only check` | `仅用于展示选择变化`, `不能代替对原始记录真实性的核实`, `这里统计的是实验所用本地资料` | Delete internal execution diary prose; state the scientific purpose directly. |
| **D2** | **Ritual / Common-Sense Disclaimers** | `cannot establish that ... would respond equally` (restating a no-interaction model), `cannot be interpreted as a probability of` | `不能据此推断……实际发布率`, `不能将保留比例解释为模型准确率`, `未赋予……实际业务限值的含义` | Delete self-evident statistical truisms; preserve only domain-specific caveats. |
| **D3** | **Null-First / Self-Undermining Framing** | Ending Abstract/Conclusions with `remains uncertain`; leading Results with `intervals included zero` repeated across consecutive sentences | `仅消除了部分偏差`, `未显示具有优势`, `尚不足以认定`, `平均改进仅为` | Lead with the substantiated primary finding and magnitude; frame uncertainty with estimation language (point estimate + precision). |
| **D4** | **Premature Cold-Watering** | Immediately following a headline finding in Results or Discussion opening with `compatible with a small widening` or `could reflect noise` | 刚展示实验增益即紧接 `但尚不能据此判断……`, `上述结果仅反映……` | Let the finding land cleanly; separate result reporting from consolidated methodological scope in Discussion/Limitations. |
| **D5** | **Stacked Hedging & Deflationary Quantifiers** | `may potentially suggest`, `only modest`, `merely`, `appears to possibly indicate` | `可能在一定程度上略微提示`, `仅为`, `只消除了部分`, `十分有限` | Replace stacked hedges with a single accurately calibrated verb (`was associated with`, `reduced`, `predicted`, `attenuated`). |
| **D6** | **Venue-Tone Mismatch** | Writing a paediatric/public-health paper like a nervous methods audit; writing an engineering paper with apologetic baseline comparisons | 将核心架构轻量化优势写成“低于重型基线”，将工程原型写成“仅验证表格逻辑” | Calibrate framing, Strengths/Limitations balance, and policy/engineering takeaways to the target venue profile. |

## Venue-Tone Calibration Matrix

Select the calibration profile matching the target publication venue:

### 1. Epidemiology, Paediatrics & Public Health (`epidemiology`)
*Exemplars: BMJ, J Epidemiol Community Health, Child: Care, Health and Development, Int J Behav Nutr Phys Act, Pediatric Obesity.*

- **Estimation over binary p-value nihilism**: Report point estimates and 95%
  CIs as continuous evidence (following *BMJ*/ASA guidance). Avoid repeating
  "confidence interval included zero" as a dismissal when a coherent point
  estimate aligns across sensitivity analyses; instead describe both the
  direction/magnitude and the precision width (e.g., *"attenuated the estimated
  gap by 15.3 s (~28%), though precision was limited under the 3 residual
  degrees of freedom"*).
- **Actionable equity & clinical framing**: Elevate statistically robust,
  modifiable findings (such as isotemporal reallocation gains) into Abstract
  Conclusions and Key Messages alongside clear observational scope.
- **Balanced Strengths & Limitations**: Lead with 3–4 concise methodological
  strengths (probability sampling, objective measurements, compositional
  modeling, paired variance estimation) before 3 focused, high-impact
  limitations. Avoid 20/80 self-flagellation ratios.

### 2. Engineering, AI & Remote Sensing Journals (`engineering`)
*Exemplars: IEEE TGRS, Remote Sensing of Environment, Information Fusion, CVPR/NeurIPS.*

- **Reframe trade-offs as Pareto advantages**: Highlight parameter efficiency
  (e.g., 20x fewer parameters for edge deployment), false-positive suppression
  at high recall, and zero-retraining threshold adaptation rather than
  apologizing for not beating a 20x larger backbone on a single metric.
- **Elevate system verification**: Position formal verification, perturbation
  interception, and provenance checks as trustworthy-AI safeguards rather than
  "offline spreadsheet checks".

### 3. Chinese Doctoral Theses & Core Journals (`thesis_zh`)
*Exemplars: CCF-T1, CSCD, 北大核心, 博士学位论文.*

- **Affirmative academic authority**: Eliminate repetitive audit disclaimers at
  the end of every experimental subsection; consolidate scientific boundaries
  into Chapter Discussion / Final Chapter Outlook.
- **Forward-looking outlook**: Frame future work as a strategic research
  roadmap rather than a checklist of current defects.

### 4. High-Impact General Science (`general`)
*Exemplars: Nature, Science, PNAS, Nature Communications.*

- **Decisive narrative spine**: Lead every section with the scientific question
  answered and the decisive quantitative contrast; reserve technical edge cases
  for Methods and Supplementary Information.

## Five-Step Dissolution Workflow

1. **Diagnostic Scan**: Run the deterministic scanner to surface D1–D6 clusters
   and compute the advisory defensive density before editing:
   ```bash
   python scripts/defensive_dissolution_check.py --scan manuscript.md --venue epidemiology --markdown
   ```
2. **Evidence & Boundary Lock**: Map every paragraph to (a) its earned
   quantitative claim, (b) its exact numbers/CIs/p-values, and (c) whether a
   local qualification genuinely changes inference.
3. **Contextual Dissolution**:
   - **Delete** D1 audit leakage and D2 common-sense disclaimers outright.
   - **Reframe** D3 null-first passages and D5 deflationary quantifiers into
     estimation-focused, active, venue-aligned scholarly prose.
   - **Relocate** D4 scattered caveats into one disciplined Limitations
     subsection.
4. **Hard Invariant Verification**: Verify zero numeric tampering, zero
   citation loss, and zero illegal causal/significance inflation:
   ```bash
   python scripts/defensive_dissolution_check.py --compare original.md revised.md --venue epidemiology --markdown
   ```
5. **Independent Review Handoff**: Pass both versions and the dissolution diff
   summary to the independent reviewer (`paper-spine-review`) to verify that
   academic confidence increased without overclaiming.
