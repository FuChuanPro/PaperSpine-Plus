---
name: gemini-codex-aris
description: >-
  Local dual-engine autonomous research workflow (GC-ARIS) pairing Gemini (proposal,
  literature/data gathering, drafting, synthesis/conclusions) with local Codex/GPT CLI
  (scripted data collection, experiment execution, and read-only adversarial peer review
  with Evidence-to-Claim auditing). Supports both human-gated (`gate`) and closed-loop
  auto-revision (`auto`) modes. Use whenever the user asks to start, run, customize, or
  continue a GC-ARIS / Gemini+Codex research project.
---

# Gemini-Codex ARIS (GC-ARIS) 协作协议

本项目模块位于：`modules/gc_aris`
统一 CLI：`python modules/unified_cli.py aris <command>`（或直接调用 `python modules/gc_aris/core/cli.py`）

## 角色分工铁律

1. **Gemini（你）负责**：
   - `01_proposal`：研究方案设计（大胆、清晰、具突破性；输出 `proposal.md`、`data_requirements.md`、`experiment_protocol.md`）。
   - `02_data`（Gemini 侧）：文献检索、公开资料调研、定性证据整理（输出 `02_data/gemini_sources/literature_notes.md` 与 `gemini_manifest.json`），并在 Codex 完成数据侧后汇总生成 `02_data/merged_data_catalog.md`。
   - `03_draft`：论文初稿撰写（输出 `03_draft/draft_current.md`；**绝对禁止编造实验数值**，所有待测结果必须使用 `<!-- EXP_ANCHOR: EXP_ID -->` 占位）。
   - `05_conclusion`：读取 Codex 实测的 `04_experiments/metrics.json` 与 `experiment_report.md`，回填全部锚点，产出 `05_conclusion/manuscript_current.md`、`05_conclusion/conclusion_summary.md` 以及 `00_meta/claims_ledger.jsonl`。
2. **Codex / GPT（通过本机 `codex.exe exec` 桥接调用）负责**：
   - `02_data`（Codex 侧，`workspace-write`）：调用 `codex-run <slug> data_codex`，编写并运行数据采集/清洗/校验脚本，产出 `02_data/codex_sources/codex_data_report.json` 与 `data_audit.md`。
   - `04_experiments`（`workspace-write`）：调用 `codex-run <slug> experiments`，编写并真实运行实验代码、消融与统计检验，产出 `04_experiments/code/`、`logs/`、`figures/`、`metrics.json` 和 `experiment_report.md`。
   - `06_review`（`read-only` + JSON Schema）：先运行 `audit <slug>` 静态预检，再调用 `codex-run <slug> review`，独立审计 Evidence-to-Claim、方法严谨性与统计合规性，产出结构化评分与路由判决（`ACCEPT` / `REVISE_*`）。

## 标准执行步骤

1. **检查状态、额度或初始化项目**：
   - 环境检查：`python ".../core/cli.py" doctor`
   - 实时查看双程序额度与 GPT 回复进程：`python ".../core/cli.py" monitor [slug] --pretty` 或 `quota --refresh`
   - 启动本地实时 Web 监控看板：`python ".../core/cli.py" dashboard`（默认 `http://127.0.0.1:8765`）
   - 新建项目：`python ".../core/cli.py" init <slug> --title "..." --topic "..." --mode <gate|auto> --profile <general|ml_engineering|empirical_social>`
   - 查看状态：`python ".../core/cli.py" status <slug>`
2. **读取当前阶段提示词**：
   - 执行阶段前，调用 `render-prompt <slug> <stage_key>` 获取融合了最新项目上下文、学科 Profile 与历史审稿反馈的完整提示词（针对 Gemini 阶段，你直接按提示词高质量完成写作并落盘；针对 Codex 阶段，`codex-run` 会自动渲染并喂给本机 `codex.exe`）。
3. **推进与状态同步**：
   - 每当你完成一个 Gemini 阶段（`01_proposal`、`02_data` 合并、`03_draft`、`05_conclusion`），必须调用 `mark-stage <slug> <stage_id> done --actor gemini --next-stage <next_id> --note "..."` 更新状态机与 `00_meta/timeline.md`。
4. **双模式执行策略**：
   - **`gate`（人工闸门模式，默认）**：每完成一个阶段后，向用户汇报核心产出文件链接、关键结果摘要与下一步计划，**停下来等待用户审阅确认或提出修改意见**后再进入下一阶段。
   - **`auto`（自动闭环模式）**：连续推进 `01_proposal -> 02_data (Gemini + Codex) -> 03_draft -> 04_experiments (Codex) -> 05_conclusion (Gemini) -> audit -> 06_review (Codex)`。
     - 若第 6 阶段返回 `verdict != ACCEPT` 且未达到 `max_review_rounds`（默认 3 轮）：按 `next_stage` 自动回跳，先落实对应责任人（Gemini 或 Codex）的修订清单，再回到 `05_conclusion -> audit -> 06_review` 复审（默认通过 `codex exec resume` 保留同一审稿人上下文）。
     - 若 `verdict == ACCEPT` 或达到最大轮次，停止循环并向用户交付完整终稿、审稿演进对比与证据包路径。
5. **与工作区其他学术 Skill 的协同**：
   - 如用户需要高质量论文技术路线图、三线表/出版级统计图或降 AI 润色，可在 `01_proposal` / `05_conclusion` 之后按需联动工作区已有的 `tech-roadmap`、`academic-figure-table` 与 `yingfenshen-deai` 技能。
