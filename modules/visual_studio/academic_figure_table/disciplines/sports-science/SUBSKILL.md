# 体育学论文制图制表子技能 v2.0 (`sports-science`)

> **实证基础**：基于 **455 篇国内外权威体育期刊论文**实证学习构建（360 篇国际顶刊 *BJSM*、*Sports Medicine*、*JSHS*、*MSSE*、*IJBNPA*、*Sports Biomechanics*、*IJSPP*、*JSCR* 等解析 **931 图 + 884 表**；95 篇国内核心体育期刊论文及《体育科学》《北京体育大学学报》《上海体育大学学报》《中国体育科技》官方规范），并按 **v2.0 反“AI 感”经典科研规范**完成重构。详尽统计见 [empirical_report.md](./empirical_report.md)。

---

## 1. 学科视觉基因与反 AI 感原则

- **篇均显示密度**：英文顶刊篇均 **2.59 图 + 2.46 表**（MSSE 设图表合计 ≤ 8 上限）；中文核心通常控制在 **2–4 图 + 2–4 表**。
- **v2.0 反 AI 感硬纪律**：
  - 所有体育学定量图、机制图与流程图均坚持**纯白底色、直角/极简线框、低饱和或纯黑白经典科研配色**，严禁大圆角网页卡片、莫兰迪浅色底板、微软雅黑全图加粗或炫技式高饱和渐变；
  - 中文体育核心期刊与硕博学位论文默认采用 **宋体 (`SimSun`) + `Times New Roman`**（`zh_core_gb_mono` 黑白印刷基准 / `zh_core_classic` 克制经典彩版），国标斜杠单位（如 `最大摄氧量/(mL·kg⁻¹·min⁻¹)`），黑白打印 100% 可区分；
  - 国际顶刊保留学科正统无衬线科学风格（`en_msse_springer` / `en_bjsm_jshs` / `en_minimalist_classic`，`Arial/Helvetica`、`Mean ± SD`、个体散点优先）。

---

## 2. 按论文类型 × 二级方向的经典画法锚定表

### 2.1 分支 A：实证研究论文 (`paper_type = research`)

| 体育二级方向 | 典型数据场景 | 首选图型与对应函数 | 必备统计/视觉要素 | 对应经典三线表 |
| :--- | :--- | :--- | :--- | :--- |
| **运动生理与营养** | 干预前后/多组生理指标对比（VO₂max、CMJ、肌力） | **柱/箱线+个体散点图** `sports_charts.plot_bar_with_points()` 或 **前后配对连线图** `plot_paired_pre_post()`（大样本宏观调查可用 `origin_matlab_plots.plot_classic_grouped_bar()`） | 均值 + ±SD 误差棒 + 个体散点/配对灰线 + 显著性括号 + 各组 $n$（*n* ≤ 30 禁用裸柱状图） | 表1 受试者基线表；表2 重复测量 ANOVA 表（含 $F, p, \eta_p^2$ / Cohen's $d$） |
| **运动生理 / 生物力学** | 步态/着地/运动时间进程动力学（0–100% 周期） | **归一化波形 + SPM1d 显著条** `sports_charts.plot_biomech_waveform()` 或 `origin_matlab_plots.plot_classic_line_curve()` | 横轴 `0–100%` 周期 + ±SD 浅阴影带 + 底部黑色 **SPM1d 显著区间横条** | 峰值运动学/动力学三线表（含效应量 $d$） |
| **穿戴设备 / 测试信效度** | IMU/GPS/手表 vs. 金标准一致性 | **Bland-Altman 一致性图** `sports_charts.plot_bland_altman()` | Bias 实线 + ±1.96 SD LoA 虚线 + 95% CI 阴影 + 精确标注 Bias/LoA | 信效度三线表（ICC、95% CI、SEM、MDC、CV%） |
| **竞技表现与体能监控** | 多维体能画像或位置负荷对比 | **多维体能雷达图** `sports_charts.plot_athlete_radar()` 或 `origin_matlab_plots.plot_classic_heatmap()` | 标准化 Z/百分位轴 + 虚实线区分群体 | 位置/等级体能与 GPS/ACWR 负荷表 |
| **体育人文社科 / 产业 / 治理** | 机制框架、SWOT-AHP 权重、SEM 路径、政策演化 | **经典 Visio/TikZ 直角框架/路径图** `tikz_visio_diagrams.render_classic_block_diagram()`（纯白直角细黑框、精炼 4–8 字短语） | 清晰因果箭头 + 标准化路径系数 $\beta$（`*`/`**`/`***`）；零圆角花哨底纹 | 信效度/CFA 表、AHP 权重表、分层/面板 DID 回归三线表 |

### 2.2 分支 B：系统综述与 Meta 分析 (`paper_type = survey`)

| 综述环节 | 首选图型与对应函数 | 必备要素 | 配套三线表 |
| :--- | :--- | :--- | :--- |
| **文献筛选流程** | **PRISMA 2020 经典直角流程图**（`tikz_visio_diagrams.render_classic_block_diagram()`，纯白 `rx=0` 细黑框） | 逐层精确记录 $n$ 与排除原因，零彩色背景板 | 纳入文献特征表（作者/年份/样本/FITT 方案/结局） |
| **效应量定量合并** | **Meta 森林图** `sports_charts.plot_forest()` | 权重缩放方块 + 95% CI 须线 + 零效应虚线 + 合并菱形 + $I^2$ | PEDro / RoB2 质量评价与亚组分析三线表 |
| **领域分类与主题框架** | **经典无框括号分类树** `tikz_visio_diagrams.render_classic_bracket_tree()` | 宋体 + `0.6 pt` 黑线 + 精炼短语 | 多研究机制/指标横向对比三线表 |

### 2.3 分支 C：硕博学位论文 (`paper_type = thesis`)

- 遵循单栏满幅与黑白打印 100% 兼容原则（`zh_core_gb_mono`）；
- 所有机制图、技术路线图与流程图必须优先提供 **Office/WPS 原生可编辑格式（`.pptx` / Word 原生绘制）**，严禁更改原稿字体颜色与全文排版，方框文字精炼模仿真实体育硕士论文写法。

---

## 3. 专用风格预设 (`style_config.json`)

通过 `engines.style_core.apply_academic_style("sports-science", lang=..., preset=...)` 调用：
1. **`zh_core_gb_mono`**（中文默认）：国标黑白印刷经典版（`SimSun` + `Times New Roman`，四边封口内向刻度，灰度+线型+纹理三重编码）。
2. **`zh_core_classic`**（中文经典彩版）：`SimSun` + `Times New Roman`，四边封口内向刻度，高对比经典深蓝/暗红/墨绿/纯黑（彻底淘汰微软雅黑）。
3. **`en_minimalist_classic`** / **`en_msse_springer`** / **`en_bjsm_jshs`**：国际体育顶刊正统无衬线预设（`Arial/Helvetica`）。

---

## 4. 体育学审稿高频雷区 (Reviewer Red Flags)

1. **禁止连续小样本数据（$n \le 30$）画裸柱状图**：必须叠加个体散点或改用配对连线/箱线散点图。
2. **禁止滥用 SEM 代替 SD**：描述样本离散度必须报告 **Mean ± SD**（非正态报告 **Median (IQR)**）。
3. **禁止生物力学波形不归一化时间轴**：必须归一化至 **0–100%** 周期并附 ±SD 阴影带。
4. **禁止表格只报 $p$ 值不报效应量与 95% CI**：同步报告 Cohen's $d$ / Hedges' $g$ / $\eta_p^2$。
5. **禁止中文图表混用英文单位与花哨配色**：严格执行国标斜杠单位与纯白三线表，严禁擅改原稿全文格式。
