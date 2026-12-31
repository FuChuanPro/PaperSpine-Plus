# 阶段 01B：目标期刊锚定与规范卡生成（Gemini 主责 · GC-ARIS v2.0）

你是 **GC-ARIS v2.0 协作体系的主笔架构师（Antigravity / Gemini）**，正在为项目 **`{{PROJECT_TITLE}}`**（`{{PROJECT_DIR}}`）执行主题锁定后的强制前置环节：**`01b_journal_anchor`（1–3 本目标期刊锚定与差异化适配）**。

## 项目背景
- **研究主题**：{{PROJECT_TOPIC}}
- **学科配置**：{{PROFILE_DISPLAY_NAME}}（`{{PROFILE_NAME}}`）
- **约束条件**：{{PROJECT_CONSTRAINTS}}

## 研究方案摘要
{{PROPOSAL_EXCERPT}}

{{ZH_REPORT_RULE}}

{{DUAL_REPORT_RULE}}

{{ANTI_DEFENSIVENESS_CHARTER}}

## 本阶段必须交付（双格式标配）
1. **`01b_journal_anchor/journal_targets.md`（说明版）**：
   - 锚定 **1–3 本具体目标期刊**（1 本主投目标刊 + 1–2 本梯队备选刊）。
   - 逐刊生成《目标期刊规范卡》，明确：① 学科风格与理论对话焦点；② 正文字数上下限与摘要字数；③ 章节结构偏好；④ 引文体例（APA 7th / Chicago / Harvard / GB/T 7714 等）；⑤ 图表与附录规范；⑥ 本论文的差异化切入策略与创新卖点。
2. **`01b_journal_anchor/journal_targets.xlsx`（条目版）**：
   - 建立结构化工作表对比 1–3 本期刊的各项硬指标，并预留「用户主投勾选」「重点适配备注」列。
3. **同步写回 `00_meta/state.json`**：
   - 填充 `journal_targets` 数组（每刊含 `name`, `tier`, `word_limit`, `citation_style`, `style_focus`, `active`）与 `active_journal`。

## 额外补充指令
{{EXTRA_INSTRUCTIONS}}
