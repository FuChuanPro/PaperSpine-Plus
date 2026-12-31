# Gemini-Codex ARIS (GC-ARIS)

> 面向本机 Windows 环境的 **Gemini（Antigravity）+ Codex（GPT）双引擎协作研究框架**，借鉴并重构自开源项目 **ARIS (Auto-Research-In-Sleep)**。

---

## 核心分工逻辑

利用两类前沿模型的天然互补优势，打破单一模型“自写自审”的盲区与高防御模型的创意保守倾向：

| 阶段 | 目录 | 主责引擎 | 沙箱/权限 | 核心产出 |
| :--- | :--- | :--- | :--- | :--- |
| **1. 方案设计** | `01_proposal/` | **Gemini** | 工作区读写 | `proposal.md`、`data_requirements.md`、`experiment_protocol.md` |
| **2. 双源数据收集** | `02_data/` | **Gemini + Codex** | Codex: `workspace-write` | 文献矩阵 + 数据采集/清洗脚本 + `merged_data_catalog.md` |
| **3. 论文初稿** | `03_draft/` | **Gemini** | 工作区读写 | `draft_current.md`（实验位留 `<!-- EXP_ANCHOR: id -->` 锚点） |
| **4. 实验执行** | `04_experiments/` | **Codex / GPT** | `workspace-write` | 可复现代码、原始 logs、图表、`metrics.json`、`experiment_report.md` |
| **5. 结论与整合** | `05_conclusion/` | **Gemini** | 工作区读写 | 回填完整稿 `manuscript_current.md`、`conclusion_summary.md`、`claims_ledger.jsonl` |
| **6. 独立对抗评审** | `06_review/` | **Codex / GPT** | `read-only` + JSON Schema | `latest_review.json` / `.md`（含 Evidence-to-Claim 审计与路由判决） |

---

## 双运行模式

- **人工闸门模式（`gate`，默认）**：每完成一个阶段自动停下，向你展示产物摘要与关键决策点，确认后再推进下一阶段。
- **自动闭环模式（`auto`）**：给定题目后连续跑完 6 个阶段；若第 6 阶段 GPT 评审未达标（综合分 `< 7.5`、单维 `< 6.5`、存在 `critical` 问题或证据矛盾），自动按 `verdict` 路由回对应阶段修订并复审，直到 `ACCEPT` 或达到 `max_review_rounds`。
- 随时可在项目运行中途通过 `set-mode` 在两种模式间切换！

---

## 快速开始

### 1. 环境体检
```powershell
python .\gemini-codex-aris\core\cli.py doctor
```
或使用便捷脚本：
```powershell
.\gemini-codex-aris\scripts\gcaris.ps1 doctor
```

### 2. 初始化一个研究项目
```powershell
.\gemini-codex-aris\scripts\gcaris.ps1 init demo-study `
  --title "基于多源融合的示例研究" `
  --topic "研究背景、核心问题与目标..." `
  --mode gate `
  --profile ml_engineering
```

### 3. 直接在 Antigravity 对话中指挥双引擎协作
本工作区已安装专属 Skill（`.agents/skills/gemini-codex-aris/SKILL.md`）。你只需在对话中直接说：
- “用 GC-ARIS 启动一个新研究：题目是……（人工闸门模式 / 自动闭环模式）”
- “推进到阶段 4，让 Codex 跑实验”
- “切到 auto 模式，自动跑完结论和 GPT 对抗评审闭环”

### 4. 实时监控 GPT 回复进程与双程序剩余额度
- **一键打开本地实时 Web 监控看板**（自动每 2 秒刷新，展示关联对话 GPT 处于「正在回复 / 已完成 / 等待用户答复 / 异常」以及 Codex + Antigravity 双程序剩余额度）：
```powershell
.\gemini-codex-aris\scripts\gcaris.ps1 dashboard
```
- **终端即时查看 / 持续刷新**：
```powershell
.\gemini-codex-aris\scripts\gcaris.ps1 monitor --pretty
.\gemini-codex-aris\scripts\gcaris.ps1 watch
.\gemini-codex-aris\scripts\gcaris.ps1 quota --refresh
```
- **Antigravity 额度自动读取说明**：若安装官方 `agy` CLI（`irm https://antigravity.google/cli/install.ps1 | iex`），看板会自动调用 `agy usage` 实时拉取；未安装前可在 Web 看板点击「同步校准」或运行：
```powershell
.\gemini-codex-aris\scripts\gcaris.ps1 quota-set-agy --remaining 85 --plan "Google AI Pro" --reset-at "2026-12-26 22:00"
```

### 5. 可选：将 Codex 协作端挂为 Antigravity 原生 MCP 工具
如果你希望 Antigravity 把 Codex 识别为原生 MCP 工具，可将 `mcp/mcp_config.example.json` 中的配置合并到 `~/.gemini/config/mcp_config.json`，然后重启/刷新 MCP 连接即可（纯 Python 标准库实现，零额外依赖）。

---

## 如何自己继续改造与完善这套架构

详见 [ARCHITECTURE.md](./ARCHITECTURE.md)：
- 改流程、模型、沙箱、审稿通过线：`config/pipeline.yaml`
- 新增学科研究规范：`config/profiles/<your_discipline>.yaml`
- 调整 Gemini/GPT 角色提示词或审稿苛刻度：`prompts/*.md`
- 修改 Codex 强制输出字段：`schemas/*.json`
- 扩展硬核校验规则（如查重/P值正则/图表规范）：`core/auditor.py`
- 接入第三个模型（Claude / DeepSeek / Ollama）：扩展 `core/codex_bridge.py`
