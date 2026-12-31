---
name: academic-figure-table
description: >-
  Generate publication-grade bilingual (Chinese and English) classic scientific paper figures
  and three-line tables modeled strictly after 2015–2022 peer-reviewed top journals (Visio/TikZ
  engineering diagrams, LaTeX Forest/bracket taxonomies, Origin/MATLAB closed-box scientific plots,
  and GB/T or booktabs three-line tables). Eliminates AI/web-UI infographic aesthetics. Use whenever
  the user asks to plot research data, draw academic diagrams/taxonomies, redesign figures, or build
  three-line tables (三线表) for Chinese (CCF-T1/CSSCI/CSCD/北大核心) or English (IEEE/IJRR/SCI/SSCI) papers.
---

# Academic Figure & Table Studio v2.0（经典科研制图与三线表总控技能）

本技能采用 **“主控定基准与文件属性 → 分支按（学科 × 论文类型）锚定画法 → 四大经典科研工具引擎渲染”** 的三层架构。所有视觉画法均以 **2015–2022 年正式出版的国内外权威期刊论文** 为实证基准（避开 2023+ AIGC/Figma 网页信息图污染），还原 **Visio / TikZ / Origin / MATLAB / LaTeX** 的经典学术出版质感。

---

## 1. 主控基准原则（Master Baseline Principles）

### 1.1 文件属性五要素锚定（Task & Document Profiling）
接到绘图或制表请求后，首先锁定以下 5 项文档属性（缺省时根据正文推断并注明）：
1. **学科方向 (`discipline`)**：如 `cs-ai-robotics`（计算机/AI/机器人/具身智能）、`sports-science`（体育学）等。
2. **论文文体 (`paper_type`)**：
   - `research`（研究性论文）：强调实证实验曲线、误差棒/置信带、消融对比、系统/控制框图与 SOTA/统计三线表；
   - `survey`（综述论文）：强调经典学术分类树、机制对比框图、多研究定量汇总与横向方法对比三线表；
   - `thesis`（硕博学位论文）：强调单栏满幅、黑白打印零失真、Word 原生可编辑图表优先且严禁改动原稿排版。
3. **期刊出版体系 (`journal_system`)**：
   - `zh_journal_mono`：中文权威期刊/学位论文**黑白印刷经典版**（宋体 + Times New Roman、国标斜杠单位 `物理量/单位`、中英文双语图题/表题、黑白灰度+线型+斜线纹理编码）；
   - `zh_journal_classic`：中文权威期刊**克制经典彩版**（纯白底、经典深蓝/暗红/墨绿/纯黑、严禁浅粉薄荷绿网页风）；
   - `en_ieee_elsevier`：英文 IEEE / IJRR / Automatica / Elsevier 工程顶刊轨（Times New Roman / Helvetica、括号单位、封口坐标轴、单栏 85 mm / 双栏 178 mm）；
   - `en_nature_science`：英文 Nature / Science 系列顶刊轨（Arial/Helvetica 无衬线、极简高对比科学配色）。
4. **物理尺寸与版面约束 (`layout`)**：严格按目标文档实测栏宽绘制（如中文双栏学报单栏 `66 mm` / 通栏 `145 mm`；IEEE 单栏 `85 mm` / 通栏 `178 mm`），确保缩至印刷实寸后字号稳定在 **7.0–9.0 pt**。
5. **交付形态与原稿保护**：
   - 图形默认输出 **纯矢量 PDF/SVG + 600 DPI PNG**（框图与分类树同步输出 **Office/WPS 原生可编辑 `.pptx`**）；
   - 表格默认输出 **可编辑 Word 三线表 `.docx` + LaTeX `booktabs` `.tex` + Markdown `.md`**；
   - 修改已有论文时，**严禁改动无关正文、字体颜色、页边距与原稿格式**，保留原稿另存新文件；**严禁编造任何数据或文献内容**。

### 1.2 反“AI 感”经典科研制图铁律（Hard Anti-AI-Slop Rules）
详见 [references/anti_ai_classic_standards.md](./references/anti_ai_classic_standards.md)，所有分支必须无条件遵守：
- **绝对禁用（AI 感/网页 UI 元凶）**：外层浅灰圆角大卡片（仪表盘风）、大圆角胶囊按钮（`rx ≥ 6 px`）、粗实色卡片标题栏、莫兰迪/Tailwind 网页粉绿浅底、微软雅黑 UI 字体、装饰性图标/emoji（`★` `•` `①` 锁头图标等）、棒棒糖/发散条等商业信息图。
- **强制采用（2015–2022 经典科研软件质感）**：
  - **框图/流程图**（模拟 **Visio / TikZ**）：**直角矩形（`rx=0`）**、纯白底（需要区分模块层级时仅用极淡灰度 `#E6E6E6` 或 45° 斜线纹理 `///`）、`0.6–0.75 pt` 纯黑细线、90° 正交折线、细长实心/V 形工程箭头、虚线子系统边界、斜体数学符号（$s_t, a_t, \pi_\theta$）。
  - **分类树**（模拟 **《自动化学报》括号树 / *IEEE TPAMI* 直角树**）：纯白底、无框宋体括号分支或直角紧凑矩形树，细黑正交枝干。
  - **定量数据图**（模拟 **Origin / MATLAB / PGFPlots**）：**四边封口黑色坐标框 + 内向短刻度**（或英刊标准经典坐标轴）、`0.8–1.2 pt` 精细数据线 + 经典空心/实心几何标记（`○ □ △ ◇`）、黑色细边带斜线纹理柱状图、直角黑框图例、`宋体 + Times New Roman`、`(a)(b)` 居于横轴正下方。
  - **三线表**（模拟 **国标 / LaTeX `booktabs`**）：纯白无花哨底纹（或极淡表头分隔）、`1.5 pt / 0.75 pt / 1.5 pt` 三线、零竖线。

---

## 2. 二维调度路由：学科 × 论文类型分支（Branch Routing）

先锁定学科与论文类型，再读取对应分支的 `SUBSKILL.md`、`style_config.json` 与 `reference_specimens/` 中的 2015–2022 真实顶刊标本：

| 学科分支 (`discipline`) | 已锚定的论文类型 (`paper_type`) | 实证与标本基准 | 分支入口 |
| :--- | :--- | :--- | :--- |
| `cs-ai-robotics`（计算机、AI、机器人、具身智能） | `research`（研究论文） / `survey`（综述论文） | **2015–2022 正式顶刊标本**（《自动化学报》2019/2022、*IEEE T-RO* 2020–2022、*IEEE TPAMI* 2020–2021、*IJRR* 2015–2021）+ 474 篇图表统计 | [cs-ai-robotics/SUBSKILL.md](./disciplines/cs-ai-robotics/SUBSKILL.md) |
| `sports-science`（体育学：生理/生物力学/运动医学/人文社科） | `research`（实证研究） / `survey`（系统综述） / `thesis`（学位论文） | **455 篇近十年国内外顶刊实证**（931 图 + 884 表）+ v2.0 反 AI 感经典规范 | [sports-science/SUBSKILL.md](./disciplines/sports-science/SUBSKILL.md) |
| 其他学科（医学、心理学、经管等） | 待新建 | 须先按 [architecture_v2.md](./references/architecture_v2.md) 完成 **2015–2022 正式出版顶刊标本采集与实证统计** | [disciplines/_template/](./disciplines/_template/SUBSKILL.md) |

---

## 3. 四大经典科研渲染引擎（Shared Classic Engines）

所有学科分支统一调用 `engines/` 下的经典制图引擎（禁止临时手写花哨网页卡片 HTML）：
1. **[engines/style_core.py](./engines/style_core.py)**：经典期刊全局样式内核（宋体+Times New Roman、四边封口轴、内向刻度、经典科学色盘与灰度编码）。
2. **[engines/origin_matlab_plots.py](./engines/origin_matlab_plots.py)**：经典 Origin / MATLAB 科学数据图引擎（带误差棒/阴影带折线图、黑白纹理分组柱状图、帕累托散点图、轨迹与误差双联图、经典矩阵热力图）。
3. **[engines/tikz_visio_diagrams.py](./engines/tikz_visio_diagrams.py)**：经典 Visio / TikZ 纯矢量工程框图与学术分类树引擎（**层级视觉编码框图式分类树 `render_classic_hierarchical_taxonomy`**、无框括号分类树、*IEEE TPAMI* 直角分类树、*IEEE T-RO* / 《自动化学报》直角闭环与子系统框图，一键导出 `.svg` + 矢量 `.pdf` + 600 DPI `.png` + 原生可编辑 `.pptx`）。
4. **[engines/three_line_table.py](./engines/three_line_table.py)**：国标 / LaTeX `booktabs` 经典三线表引擎（一键输出 `.docx` + `.tex` + `.md`，支持双语表题、粗体最佳/下划线次佳与纯白经典印刷模式）。

---

## 4. 投前视觉与“去 AI 感”自检门禁（Visual QA Gate）

每次生成图形或修改 Word 后，**必须使用 `read_file` 查看渲染后的 PNG（或 WPS 导出页面）**，对照 [references/quality_checklist.md](./references/quality_checklist.md) 逐项核验：
1. **反 AI 感检查**：是否有圆角大卡片、莫兰迪网页色、微软雅黑、商业信息图样式？有则打回重绘；
2. **印刷实寸可读性**：字体是否清晰无乱码、无截断、无重叠、斜体变量与国标斜杠单位是否规范；
3. **黑白打印兼容**：去色转灰度后，各曲线/柱体/模块层级是否仍一目了然。

## 5. 参考文档索引
- [v2.0 总体架构与 2015–2022 正式顶刊学习协议](./references/architecture_v2.md)
- [反 AI 感经典科研制图参数对照规范](./references/anti_ai_classic_standards.md)
- [中英文学术图表与三线表排版规范](./references/bilingual_typography_and_layout.md)
- [投前视觉、统计学与去 AI 感自检清单](./references/quality_checklist.md)
