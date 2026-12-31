# 总体技能设计规划与多学科扩展路线图（历史归档 v1.0）

> [!NOTE]
> **v2.0 架构已正式上线**：本文件保留为 v1.0 历史多学科扩展规划（`medicine` / `psychology` / `economics` Phase 3–5 路线参考）。**当前生效的三层架构、反“AI 感”硬规范与 2015–2022 正式出版顶刊实证学习协议请以 [architecture_v2.md](./architecture_v2.md) 与 [anti_ai_classic_standards.md](./anti_ai_classic_standards.md) 为准。**

## 1. 设计目标与核心原则

`academic-figure-table` 旨在成为一个**“数据驱动、学科自适应、中英文双语原生”**的论文制图制表技能体系，解决通用 AI 绘图工具“千篇一律、不懂学科规范、中英文排版混杂、表格无法直接投稿”四大痛点。

### 四大架构原则
1. **实证先行原则 (Empirical-First ≥ 300 Papers/Discipline)**：任何新学科子技能上线前，必须完成**近十年（2016–2026）≥ 300 篇国内外权威期刊论文**的语料采集与量化分析（包含国际顶刊全文 XML 图题/表头解析 + 国内 CSSCI/CSCD/北大核心期刊特征分析），拒绝凭主观印象拼凑风格。
2. **渐进式披露原则 (Progressive Disclosure)**：总控 `SKILL.md` 仅承担路由与通用 SOP（<150 行），各学科深度知识、参数 JSON、实证报告与绘图函数完全隔离在 `disciplines/<discipline>/` 中，调用时按需读取，最大限度节省上下文 Token。
3. **中英文双轨原生原则 (Bilingual Dual-Track)**：同一数据底层支持一键切换 **英文 SCI/SSCI 顶刊轨**、**中文核心彩图轨**、**中文核心黑白印刷轨**，自动切换字体、栏宽、单位写法（`VO₂max (mL·kg⁻¹·min⁻¹)` vs `最大摄氧量/(mL·kg⁻¹·min⁻¹)`）、统计记法（`Mean ± SD` vs `x̄ ± s`）与三线表格式。
4. **代码化与可编辑交付原则 (Code-Driven & Editable Deliverables)**：所有图形均通过 Python (`matplotlib`/`seaborn`/`scipy`) 可复现脚本生成 300–600 DPI 位图 + 矢量 PDF/SVG；所有表格均通过 `python-docx` 与 LaTeX `booktabs` 生成**真正可编辑的 Word/LaTeX 三线表**。

---

## 2. 总体目录架构

```text
.agents/skills/academic-figure-table/
├── SKILL.md                                  # 总控路由（识别学科/语言/刊级/尺寸 → 调度子技能）
├── references/
│   ├── architecture_roadmap.md               # 本文档：总体规划与 300+ 论文学习协议
│   ├── bilingual_typography_and_layout.md    # 中英文双语排版、单位、字体与栏宽规范
│   └── quality_checklist.md                  # 投前 12 项视觉与统计自检清单
├── scripts/
│   ├── style_engine.py                       # 跨学科统一样式引擎（读取各学科 style_config.json）
│   └── three_line_table.py                   # 通用学术三线表生成器（.docx + .tex + .md）
└── disciplines/
    ├── _template/                            # 新学科接入标准模板
    ├── sports-science/                       # [Phase 1 已完成] 体育学（455 篇论文实证）
    ├── cs-ai-robotics/                       # [Phase 2 已完成] 计算机/AI/机器人/具身智能（474 篇论文实证：研究+综述）
    ├── medicine/                             # [Phase 3 规划] 医学与生命科学
    ├── psychology/                           # [Phase 4 规划] 心理学与教育学
    └── economics/                            # [Phase 5 规划] 经济学与管理学
```

---

## 3. 新学科 ≥300 篇权威论文实证学习标准协议 (SOP)

后续扩展任意新学科时，统一执行以下 5 步实证学习流水线：

1. **权威期刊池锁定**：
   - 国际顶刊（英文）：选取 JCR Q1 / 学科排名前 10–15 的权威 SCI/SSCI/顶会期刊（OA 全文优先，经由 NCBI PMC / Europe PMC / arXiv / OpenAlex 采集，单学科 ≥ 200 篇）。
   - 国内顶刊（中文）：选取该学科 CSSCI / CSCD / 北大核心前 5–8 名权威中文期刊（经由 OpenAlex + 官方《投稿须知》采集，单学科 ≥ 100 篇）。
   - 时间窗口严格限定为**近十年（2016–2026）**，总学习样本量 **≥ 300 篇**。
2. **全量图表结构解析**：
   - 解析全文 JATS XML / LaTeX 源码中的全部 `<fig>` 图题与 `<table-wrap>` 表题/表头/行列维度/表注。
   - 统计：篇均图/表密度、二级研究方向图型偏好矩阵、多面板复合图比例、误差线与不确定度表达比例、表格行列中位数、高频统计工具与报告规范（PRISMA/CONSORT/STROBE/APA 等）。
3. **中英文期刊官方《投稿须知》核验**：
   - 对照国内外顶刊官方 Author Guidelines，提取硬性排版约束（如栏宽、DPI、禁用的图型如裸柱状图、字体与斜体规范、三线表线宽规范）。
4. **学科风格参数固化 (`style_config.json` + `SUBSKILL.md`)**：
   - 将实证统计结果转化为机器可读的 `style_config.json`（配色、字号、线宽、栏宽、灰度样式、标注规范）与代理可读的 `SUBSKILL.md`（图表路由矩阵、表格模板规范、审稿雷区清单）。
5. **学科专用图库开发与双语闭环验证 (`scripts/` + `examples/`)**：
   - 为该学科 Top 5–6 高频专业图表编写可复用 Python 函数，并生成中英文双语实证验证图与可编辑 `.docx` 三线表，经人工视觉检查确认无误后正式上线。

---

## 4. 多学科扩展路线图 (Planned Discipline Matrix)

| 阶段 | 学科子技能 | 拟定权威期刊池（中/英文） | 核心特色图型预判（待 ≥300 篇实证校验） |
| :--- | :--- | :--- | :--- |
| **Phase 1 (已完成)** | `sports-science` 体育学 | BJSM, Sports Med, JSHS, MSSE, IJBNPA, JISSN, Sports Biomech, IJSPP, JSCR + 《体育科学》《北体学报》《上体学报》《中国体育科技》 | 柱+个体散点图、0–100% 生物力学波形+SD阴影+SPM1d、PRISMA/森林图、Bland-Altman、配对轨迹图、体能雷达图、人文社科机制/SEM图 |
| **Phase 2 (已完成)** | `cs-ai-robotics` 计算机/AI/机器人/具身智能（研究+综述） | NeurIPS, ICML, ICLR, CVPR, ICRA, IROS, RSS, CoRL, IEEE T-RO, TPAMI, Science Robotics, ACL + 《计算机学报》《软件学报》《自动化学报》《机器人》《计算机研究与发展》《中国科学：信息科学》 | **研究轨**：多随机种子训练曲线±SD阴影、精度–延迟帕累托前沿、多任务/消融分组柱状图、机器人参考–实测轨迹与误差收敛子图、顺序色热力图、SOTA 粗体/下划线+`↑/↓`+`√/×`三线表；**综述轨**：横向层次化分类树、历史演进时间轴、文献计量双轴趋势图、`√/×/○` 方法特性矩阵大表 |
| **Phase 3** | `medicine` 医学 | NEJM, Lancet, JAMA, BMJ, Nature Med, Circulation + 《中华医学杂志》《中华流行病学杂志》 | Kaplan-Meier 生存曲线（含风险人数表）、森林图/亚组分析、ROC/DCA 临床决策曲线、列线图 Nomogram、泳道图/瀑布图、Table 1 基线表 |
| **Phase 4** | `psychology` 心理学 | Psychological Science, JPSP, JEP, NeuroImage + 《心理学报》《心理科学进展》 | Raincloud 雨云图、调节效应简单斜率图、SEM/中介路径图、ERP 脑电波形与头皮地形图、APA 第 7 版标准三线表 |
| **Phase 5** | `economics` 经管社科 | AER, QJE, Econometrica, JFE, SMJ + 《经济研究》《管理世界》《中国工业经济》 | DID 平行趋势动态效应图（事件研究法）、空间分布地图、异质性系数森林图、回归结果多列嵌套表（含固定效应/聚类标准误与星号） |
