# Academic Figure & Table Studio v2.0 总体架构与 2015–2022 顶刊实证学习协议

## 1. v2.0 架构重构动机（为什么推翻 v1.0？）

v1.0 按单一粗学科建目录、采集 2016–2026 年含大量 2024–2026 arXiv 预印本的语料、并混用偏现代网页/Figma 风格圆角卡片绘图，导致生成的图表虽然整齐但带有明显的 **“AI 感 / 商业 PPT 信息图感”**，不符合国内外权威期刊（《自动化学报》《机器人》《计算机学报》、*IEEE T-RO*、*IEEE TPAMI*、*IJRR*、*Science*/*Nature*）长期沉淀的经典科研制图美学。

**v2.0 推翻重做为三层清晰架构**：
1. **主控层 (`SKILL.md`)**：只管通用基准原则——锁定五项文件属性（学科、文体、期刊体系、物理栏宽、交付形态）与**反 AI 感经典科研制图铁律**。
2. **分支层 (`disciplines/<discipline>/`)**：按 **“学科 × 论文类型（研究论文 / 综述论文 / 学位论文）”** 锚定每类场景该画什么图、配什么表、遵循哪本 2015–2022 正式出版顶刊的经典画法，并附带真实原图标本 (`reference_specimens/`)。
3. **经典工具引擎层 (`engines/`)**：严格还原传统科研软件质感，拆分出 4 个通用可复用引擎：
   - `engines/style_core.py`（经典期刊排版内核）
   - `engines/origin_matlab_plots.py`（Origin / MATLAB / PGFPlots 封口科学数据图引擎）
   - `engines/tikz_visio_diagrams.py`（Visio / TikZ 直角工程框图与《自动化学报》括号树 / TPAMI 直角分类树引擎）
   - `engines/three_line_table.py`（国标 / LaTeX `booktabs` 经典三线表引擎）

---

## 2. 目录结构

```text
.agents/skills/academic-figure-table/
├── SKILL.md                                  # v2.0 总控：文件属性锚定 + 反AI感铁律 + 分支路由
├── references/
│   ├── architecture_v2.md                    # 本文档：v2.0 架构与 2015–2022 实证学习协议
│   ├── anti_ai_classic_standards.md          # 去AI感硬规范（Visio/TikZ/Origin/MATLAB精确参数）
│   ├── bilingual_typography_and_layout.md    # 中英文双语字体、国标斜杠单位与栏宽规范
│   └── quality_checklist.md                  # 投前 12 项视觉、统计与去AI感自检清单
├── engines/
│   ├── style_core.py                         # 统一经典样式内核
│   ├── origin_matlab_plots.py                # Origin/MATLAB 经典科学定量绘图引擎
│   ├── tikz_visio_diagrams.py                # Visio/TikZ 经典工程框图与学术分类树引擎
│   └── three_line_table.py                   # 国标/booktabs 经典三线表引擎
├── scripts/                                  # 向后兼容垫片（转发至 engines/）
└── disciplines/
    ├── _template/                            # v2.0 新学科接入模板（研究/综述双轨+标本目录）
    ├── cs-ai-robotics/                       # 计算机/AI/机器人/具身智能（2015–2022正式顶刊标本 + 474篇统计）
    └── sports-science/                       # 体育学（455篇实证 + v2.0经典规范升级）
```

---

## 3. 新分支 2015–2022 正式出版顶刊学习协议（SOP）

扩展任意新学科分支（如医学、心理学、经管、材料机械）时，必须执行以下 5 步：
1. **锁定 2015–2022 正式出版顶刊池（严禁混入 2023+ 未审稿预印本）**：
   - 国际顶刊（英文）：JCR Q1 学科旗舰刊（如 *IEEE T-RO / TPAMI / IJRR / Automatica*、*NEJM / Lancet / BMJ*、*AER / QJE*）；
   - 国内顶刊（中文）：对应学科顶级中文学报正式刊印版 PDF（如《自动化学报》《机器人》《计算机学报》《体育科学》《中华医学杂志》《经济研究》）。
2. **视觉标本实采与量测 (`reference_specimens/`)**：
   - 真实下载并视觉查看该学科 2015–2022 正式出版 PDF 中的经典框图、分类树、定量数据图与三线表，留存核心标本截图，量测真实线宽、边框、字体、刻度、图例与配色纪律。
3. **区分论文文体锚定画法 (`SUBSKILL.md`)**：
   - 明确拆出 **研究性论文 (`research`)**、**综述论文 (`survey`)**（及必要时的 **学位论文 `thesis`**）各自对应的“场景 → 经典图型 → 调用引擎函数 → 对应三线表”锚定表。
4. **参数固化 (`style_config.json`)**：
   - 固化黑白印刷版（默认基准）与克制经典彩版预设，严禁莫兰迪网页色与大圆角。
5. **标杆验证与视觉自检 (`examples/`)**：
   - 用 `engines/` 生成该学科的经典去 AI 感标杆图，经 `read_file` 逐图人工视觉审校并对照真实 2015–2022 标本确认“零 AI 感”后方可上线。
