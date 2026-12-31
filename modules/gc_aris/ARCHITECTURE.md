# Gemini-Codex ARIS (GC-ARIS) 架构设计与改造指南

本项目脱胎于开源项目 **ARIS (Auto-Research-In-Sleep)** 的核心思想（Markdown 驱动、无重型框架锁定、跨模型对抗审稿、Evidence-to-Claim 证据链审计），并针对 **Gemini（主控/创造者）+ Codex/GPT（实验执行者/独立审稿人）** 的双引擎互补模式进行了深度重构。

---

## 1. 为什么这样分工？（对比原版 ARIS 的核心演进）

| 维度 | 原版 ARIS | 本项目 GC-ARIS（改造增强版） |
| :--- | :--- | :--- |
| **主控引擎** | Claude Code（同时负责构思、写代码、跑实验、写论文） | **Gemini（Antigravity）**：发挥低防御、高发散、长上下文整合优势，负责**出方案、收集文献资料、写初稿、提炼结论** |
| **协作引擎** | Codex / GPT 仅作为外部审稿人（Reviewer） | **Codex / GPT 承担双核心职责**：1) 与 Gemini **协同数据收集**并独立负责**实验代码编写与执行**（`workspace-write` 沙箱）；2) 独立执行**对抗评审**（`read-only` 沙箱） |
| **通信协议** | Markdown Skill + 外部 MCP Server | **三层解耦**：原生 `codex exec` + `--output-schema` 强类型 JSON 合约 + 会话 `resume` 续接，同时附带零依赖 stdio MCP Server 可选接入 |
| **推进模式** | 偏重夜间全自动无人值守 | **双模式兼顾**：默认 `gate` 人工闸门（每阶段停下由你把关），也可一键切换 `auto` 全自动对抗闭环（评审未达标自动回环迭代） |
| **可改造性** | 约 80+ 离散 Skill，改流程需跨文件调整 | **配置 + 提示词 + Schema + 状态机四层分离**：改 `pipeline.yaml` 调流程，改 `prompts/*.md` 调风格，改 `schemas/*.json` 调验收标准 |

---

## 2. 六阶段协作与对抗闭环图

```mermaid
flowchart TD
    U["用户提出研究题目与约束"] --> S1["阶段 1 · 方案设计 (Gemini)<br/>proposal.md / data_requirements.md / experiment_protocol.md"]
    S1 --> G1{"模式判断<br/>gate=人工确认 / auto=自动"}
    G1 --> S2A["阶段 2A · 文献与公开资料收集 (Gemini)<br/>02_data/gemini_sources/"]
    G1 --> S2B["阶段 2B · 脚本采集与数据体检 (Codex: workspace-write)<br/>02_data/codex_sources/"]
    S2A --> S2M["阶段 2 合并 · 统一数据底座<br/>02_data/merged_data_catalog.md"]
    S2B --> S2M
    S2M --> S3["阶段 3 · 论文初稿撰写 (Gemini)<br/>03_draft/draft_vN.md (含 EXP_ANCHOR 锚点)"]
    S3 --> S4["阶段 4 · 实验设计与执行 (Codex: workspace-write)<br/>04_experiments/code + logs + figures + metrics.json"]
    S4 --> S5["阶段 5 · 实验回填与结论撰写 (Gemini)<br/>05_conclusion/final_manuscript_vN.md + claims_ledger.jsonl"]
    S5 --> A0["程序化静态预检 (auditor.py)<br/>核查锚点/指标文件/证据台账完整性"]
    A0 --> S6["阶段 6 · 独立对抗评审 (Codex: read-only + JSON Schema)<br/>06_review/review_round_N.json & .md"]
    S6 --> V{"审稿判决 verdict"}
    V -->|"ACCEPT (评分达标且无阻塞项)"| DONE["输出终稿与完整证据包"]
    V -->|"REVISE_CONCLUSION_OR_DRAFT"| S5
    V -->|"REVISE_EXPERIMENTS"| S4
    V -->|"REVISE_DATA"| S2M
    V -->|"REVISE_PROPOSAL"| S1
```

---

## 3. 四层可改造扩展点（如何自己继续完善这套架构）

1. **流程与策略层（`config/pipeline.yaml` & `config/profiles/*.yaml`）**
   - 调整审稿通过阈值（`pass_score`）、最大自动迭代轮次（`max_review_rounds`）、Codex 使用的具体模型（如默认账号模型或指定 `o3` / `gpt-5.x` 等）。
   - 新增学科 Profile（例如医学临床、体育科学、金融计量、深度学习），自动注入不同的统计检验与伦理/基线规范。
2. **角色提示词层（`prompts/*.md`）**
   - 每个阶段都有独立 Markdown 提示词文件，支持变量替换（如 `{{PROJECT_TITLE}}`, `{{DISCIPLINE_RULES}}`, `{{PREVIOUS_REVIEW}}`）。
   - 例如想让 GPT 审稿更“毒舌”或按特定期刊（如顶会 NeurIPS / CSSCI / SCI 一区）标准打分，直接编辑 `prompts/06_review_codex.md` 即可。
3. **结构化契约层（`schemas/*.json`）**
   - 利用本机 `codex exec --output-schema` 原生能力，强制 Codex 在数据收集、实验执行、对抗评审阶段输出严格合法的 JSON。
   - 修改 Schema 即可增减必须回报的字段（例如增加 `reproducibility_score` 或 `ethical_risks`）。
4. **编排与工具层（`core/*.py` & `mcp/codex_partner_mcp.py`）**
   - `core/codex_bridge.py`：可自由扩展额外模型后端（如将来接入 Claude、DeepSeek、本地 Ollama），实现三模型博弈。
   - `core/auditor.py`：可增加自定义硬校验脚本（如查重检查、公式校验、图表分辨率检查、P 值一致性正则核查）。
   - `mcp/codex_partner_mcp.py`：纯标准库 stdio MCP Server，随时可挂进 Antigravity 全局 MCP 配置。
