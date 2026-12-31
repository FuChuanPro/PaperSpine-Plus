# Gemini ↔ Codex Collaboration Protocol (`PaperSpine Unified Studio`)

This document specifies how **Gemini (Antigravity)** and **OpenAI Codex CLI**
collaborate inside the unified `PaperSpine` repository without stepping on each
other's files, inflating claims, or breaking repository invariants.

---

## 1. Role & Sandbox Matrix

| Stage | Primary Actor | Codex Sandbox | Schema / Gate | Key Deliverables |
| :--- | :--- | :--- | :--- | :--- |
| `01_proposal` | Gemini | — | Proposal checklist | `01_proposal/proposal.md`, `experiment_protocol.md` |
| `01b_journal_anchor` | Gemini | — | Target journal card | `01b_journal_anchor/journal_targets.md` |
| `02_data` (parallel) | Gemini + Codex | `workspace-write` | `schemas/data_codex_output.schema.json` | `02_data/merged_data_catalog.md`, `codex_data_report.json` |
| `03_draft` | Gemini | — | PaperSpine Followwriting (`M1`) | `03_draft/draft_current.md` (with `EXP_ANCHOR`) |
| `04_experiments` | Codex | `workspace-write` | `schemas/experiment_output.schema.json` | `04_experiments/metrics.json`, `code/`, `logs/` |
| `04b_visuals` | Gemini + Visual Studio | — | Anti-AI-Slop Visual QA (`M4`) | `04_experiments/figures/*.{pdf,svg,png,pptx}`, three-line tables |
| `05_conclusion` | Gemini | — | Anchor backfill + `claims_ledger.jsonl` | `05_conclusion/manuscript_current.md` |
| `05b_dissolution` | Gemini + Deterministic Guard | — | `defensive_dissolution_check.py --compare` (`M2`) | Venue-calibrated manuscript + `PASS` invariant report |
| `06a_first_review` | Codex | `read-only` | `schemas/first_review_rigor.schema.json` | `06_review/first_review/first_review_rigor_r*.json` |
| `06b_second_review` | Gemini + Codex (parallel) | `read-only` | `schemas/second_review_editorial.schema.json` (`anti_defensiveness_check`) | `06_review/second_review/consensus_r*.md` |

---

## 2. Standard CLI & MCP Invocation Commands

### Unified Control Tower
```bash
# 1. Inspect health of all 5 unified modules + Codex CLI detection
python modules/unified_cli.py status

# 2. Generate a venue-calibrated 8-stage Gemini+Codex execution plan
python modules/unified_cli.py plan --slug my-study --venue epidemiology --mode gate

# 3. Scan or verify Defensive-Writing Dissolution invariants (EN or ZH)
python modules/unified_cli.py dissolve --scan manuscript.md --venue epidemiology
python modules/unified_cli.py dissolve --compare orig.md revised.md --venue epidemiology

# 4. Delegate to GC-ARIS dual-engine CLI (init / status / codex-run / audit / monitor)
python modules/unified_cli.py aris doctor
python modules/unified_cli.py aris status <slug>

# 5. Render whole-paper technical roadmap (editable PPTX + PDF + 480-DPI PNG)
python modules/unified_cli.py roadmap <spec.json> -o <out_dir>
```

### Native Codex Session Handoff
When Codex is invoked directly inside this repository (via `codex exec` or the
`/paperspine` prompt overlay in `src/adapters/codex/prompts/paperspine.md`):
1. Read `UNIFIED_ARCHITECTURE.md` and the active project's `00_meta/state.json`.
2. In `workspace-write` stages (`02_data`, `04_experiments`), write only inside
   the stage directory and emit valid JSON conforming to `modules/gc_aris/schemas/`.
3. In `read-only` stages (`06a_first_review`, `06b_second_review`), never modify
   manuscript files; evaluate both scientific rigor and `anti_defensiveness_check`
   against the target journal card.
4. Before approving any revised manuscript, verify `defensive_dissolution_check.py --compare`
   returns `invariants_ok = true` (zero fabricated numbers, zero dropped citations,
   zero illegal causal/significance inflation).
