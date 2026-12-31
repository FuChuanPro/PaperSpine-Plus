# PaperSpine Unified Studio — Master Architecture & Modular Plan

> **Branch:** `feat/unified-codex-studio`  
> **Core Mission:** Unify **PaperSpine** (contribution-first followwriting & multi-host skill packaging), **Defensive-Writing Dissolution** (bilingual D1–D6 de-defensivization & deterministic numeric/causal invariant checks), **GC-ARIS v2.0** (Gemini + Codex dual-engine autonomous research pipeline), and **Classic Visual Studio** (`academic-figure-table` v2.0 + `tech-roadmap`) into a single Codex-ready modular research platform.

---

## 1. End-to-End Dual-Engine Architecture

```mermaid
flowchart TD
    U["Research Question / Dataset / Draft"] --> M3_P["M3 GC-ARIS: 01_proposal & 01b_journal_anchor (Gemini)<br/>Target journal card + discipline profile"]
    M3_P --> M3_D["M3 GC-ARIS: 02_data Parallel Collection (Gemini + Codex workspace-write)<br/>Literature synthesis + scripted data audit"]
    M3_D --> M1_W["M1 PaperSpine Followwriting: 03_draft (Gemini)<br/>Reference-guided structure + EXP_ANCHOR placeholders"]
    M1_W --> M3_E["M3 GC-ARIS: 04_experiments (Codex workspace-write)<br/>Reproducible code + logs + metrics.json"]
    M3_E --> M4_V["M4 Classic Visual Studio (Gemini / Python Engines)<br/>Visio/TikZ diagrams + Origin/MATLAB plots + booktabs tables + Tech Roadmap"]
    M4_V --> M1_C["M1 + M3: 05_conclusion Backfill (Gemini)<br/>Zero-fabrication anchor backfill + claims_ledger.jsonl"]
    M1_C --> M2_D["M2 Defensive-Writing Dissolution<br/>D1-D6 bilingual scan + venue-tone calibration + hard invariant check"]
    M2_D --> M3_R1["M3 GC-ARIS: 06a_first_review Rigor Audit (Codex read-only + JSON Schema)<br/>Evidence-to-Claim & statistical integrity"]
    M3_R1 --> M3_R2["M3 + M2: 06b_second_review Dual Editorial Consensus (Gemini + Codex)<br/>Acceptance potential + anti_defensiveness_check"]
    M3_R2 -->|ACCEPT| OUT["Editable Manuscript (DOCX / LaTeX / PDF) + Vector Figures + Evidence Package"]
    M3_R2 -->|REVISE_*| M1_C
```

---

## 2. Five-Module Breakdown & Ownership Boundaries

| Module | Directory | Primary Owner | Core Responsibilities | Deterministic Gates / Outputs |
| :--- | :--- | :--- | :--- | :--- |
| **M1 · PaperSpine Core** | `src/skill/`, `paperspine5/`, `dist/` | Gemini / Codex (Shared Skill) | Contribution-first intake, reference-guided Followwriting, citation verification, LaTeX/Word rendering, 4-host distribution (`claude`, `codex`, `openclaw`, `hermes`). | `contribution_check.py`, `results_validation_check.py`, `latex_guard.py`, `word_guard.py`, `test_skill_structure.py` |
| **M2 · Defensive-Writing Dissolution** | `src/skill/references/defensive-dissolution.md`, `src/scripts/defensive_dissolution_check.py` | Gemini (Writer) + Codex (Auditor) | Bilingual (EN/ZH) detection & dissolution of D1–D6 over-defensive pathologies; venue-tone calibration (`epidemiology`, `engineering`, `thesis_zh`, `general`). | `defensive_dissolution_check.py --scan / --compare` (hard checks: zero fabricated numbers, zero dropped citations, zero illegal causal/significance inflation) |
| **M3 · GC-ARIS Dual-Engine Pipeline** | `modules/gc_aris/` (`core/`, `config/`, `prompts/`, `schemas/`, `mcp/`) | Gemini (Stages 01/01b/02A/03/05/06b) + Codex (Stages 02B/04/06a/06b) | Dual-engine state machine (`gate` human-gated / `auto` closed-loop), `codex exec` + `--output-schema` JSON bridge, session `resume`, real-time quota monitor & dashboard, stdio MCP server. | `core/auditor.py`, `schemas/*.schema.json`, `00_meta/claims_ledger.jsonl`, `06_review/second_review/consensus_r*.md` |
| **M4 · Classic Visual & Roadmap Studio** | `modules/visual_studio/academic_figure_table/`, `modules/visual_studio/tech_roadmap/` | Gemini (Design & Visual QA) + Codex (Data Extraction) | 2015–2022 anti-AI-slop scientific figures (`style_core.py`, `origin_matlab_plots.py`, `tikz_visio_diagrams.py`, `three_line_table.py`) and whole-paper technical roadmaps (`render_roadmap.py`). | 600 DPI PNG + vector PDF/SVG + editable PPTX + GB/T / `booktabs` `.docx`/`.tex`/`.md` tables |
| **M5 · Codex Collaboration & Unified CLI** | `modules/codex_collab/`, `modules/unified_cli.py`, `src/adapters/codex/` | Cross-Host Control Tower | Single CLI entrypoint uniting all 4 modules; explicit Gemini ↔ Codex workspace contract, sandbox rules (`workspace-write` vs `read-only`), and Codex slash-prompt overlay. | `python modules/unified_cli.py <status\|plan\|dissolve\|aris\|roadmap>`, `tests/test_unified_suite.py` |

---

## 3. Gemini ↔ Codex Collaboration Contract

See [modules/codex_collab/CODEX_COLLAB_PROTOCOL.md](modules/codex_collab/CODEX_COLLAB_PROTOCOL.md) for the complete wire specification. In summary:

1. **Clear Division of Strengths**:
   - **Gemini / Antigravity**: Proposal design, target journal anchoring, literature synthesis, reference-guided drafting (`M1`), classic figure/roadmap visual design & QA (`M4`), defensive-writing dissolution (`M2`), and editorial synthesis.
   - **Codex / GPT CLI**: Scripted data collection & cleaning (`workspace-write`), reproducible experiment execution & statistical testing (`workspace-write`), independent rigor review (`read-only` + JSON Schema), and parallel editorial consensus (`read-only` + `anti_defensiveness_check`).
2. **Zero-Hallucination Anchor Handoff**:
   - Gemini drafts using `<!-- EXP_ANCHOR: EXP_ID -->` placeholders; Codex writes real metrics into `04_experiments/metrics.json`; Gemini backfills exact values; `core/auditor.py` + `defensive_dissolution_check.py` verify 100% numeric & citation integrity before review.
3. **Host Compatibility**:
   - All `src/` changes propagate cleanly to `dist/{claude,codex,openclaw,hermes}` via `sync_local_installs.py --dist-only`, keeping PaperSpine's repository discipline and test suite 100% intact.

---

## 4. Phased Modular Roadmap

- **Phase 1 — Unified Foundation (Completed on `feat/unified-codex-studio`)**
  - Merge `PaperSpine` + `Defensive-Writing Dissolution` + `GC-ARIS v2.0` + `Academic Figure & Table Studio v2.0` + `Tech Roadmap Studio`.
  - Establish `modules/unified_cli.py`, `CODEX_COLLAB_PROTOCOL.md`, Codex prompt adapter updates, and automated regression tests (`test_defensive_dissolution_check.py`, `test_unified_suite.py`, `test_skill_structure.py`).
- **Phase 2 — Automated Cross-Module Hooks (Next)**
  - Call `defensive_dissolution_check.py --compare` automatically inside `modules/gc_aris/core/auditor.py` prior to `06a_first_review` and surface its JSON metrics in `06b_second_review`.
  - Add a `--figure-spec` bridge in `modules/unified_cli.py` that converts `04_experiments/metrics.json` directly into `origin_matlab_plots.py` / `three_line_table.py` payloads.
- **Phase 3 — Discipline & Venue Profile Expansion**
  - Align `modules/gc_aris/config/profiles/*.yaml`, `modules/visual_studio/*/disciplines/`, and `defensive-dissolution.md` venue matrices (`epidemiology`, `engineering`, `thesis_zh`, `management`, `agronomy`, `sports-science`, `general`) under a shared profile registry.
- **Phase 4 — Unified Workbench & Release Packaging**
  - Expose Defensive-Dissolution diff views and Visual Studio preview cards inside the GC-ARIS / PaperSpine Web dashboard and package a single V6 release bundle.
