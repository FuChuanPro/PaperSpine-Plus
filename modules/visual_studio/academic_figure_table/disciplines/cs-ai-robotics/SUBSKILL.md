# 计算机、人工智能、机器人与具身智能子技能 v2.0 (`cs-ai-robotics`)

> **实证与标本基准（2015–2022 正式出版顶刊锁定）**：
> - **视觉画法标本库**（[reference_specimens/](./reference_specimens/)）：直接量测 2015–2022 年正式出版的国内外旗舰期刊原图，包括 **《自动化学报》2019（刘乃军等，图 1–2）**、**《自动化学报》2022（黄艳龙等，图 2/5/6）**、***IEEE T-RO* 2021（Wu 等，Fig. 2）**、***IEEE T-RO* 2022（Lauri 等，Fig. 2）**、***IEEE TPAMI* 2021（De Lange 等，Fig. 1–2，3,318 次引用）**。详见 [empirical_2015_2022_report.md](./empirical_2015_2022_report.md)。
> - **图表密度统计基准**（[empirical_report.md](./empirical_report.md)）：研究性论文篇均 **10.47 图 + 8.61 表**（40.3% 含 `Algorithm` 伪代码框）；综述论文篇均 **7.39 图 + 7.31 表**（41.4% 表格为横向方法特性对比大表）。

---

## 1. 本分支核心视觉基因（彻底杜绝 2023+ 网页/AI 信息图感）

1. **严格仿真传统科研绘图软件**：
   - **架构/控制/机制/协议框图** → 仿真 **Visio / LaTeX TikZ**（调用 `engines/tikz_visio_diagrams.py`）：`rx=0` 严格直角矩形、纯白底、`0.6–0.75 pt` 纯黑细线、虚线子系统分区、经典浅灰 `#E6E6E6` 或 45° 斜线纹理 `///` 编码语义、90° 正交折线、细长工程箭头、斜体数学变量（$s_t, a_t, r_t, \pi_0, \pi_1, \Delta$）。
   - **综述分类树** → 中文顶刊首选 **《自动化学报》2019 图 1 无框宋体括号树**（`render_classic_bracket_tree`）；英文顶刊或高密度层级用 ***IEEE TPAMI* 2021 Fig. 1 直角紧凑矩形树**（`render_classic_rect_tree`）。
   - **定量实验/统计汇总图** → 仿真 **Origin / MATLAB / PGFPlots**（调用 `engines/origin_matlab_plots.py`）：**四边封口纯黑坐标框 + 内向短刻度 + 淡灰虚线网格 + 直角黑框图例 + 空心/实心经典标记（`○ □ △ ◇`）+ 黑色细边带斜线纹理柱状图 + 横轴正下方居中 `(a)` `(b)`**。
   - **三线表** → 仿真 **国标 GB/T & LaTeX `booktabs`**（调用 `engines/three_line_table.py`）：纯白底、`1.5 pt / 0.75 pt / 1.5 pt` 三线、零竖线、主实验表标 `↑/↓` 且 `**粗体最佳**` + `__下划线次佳__`。
2. **中英文排版硬轨**：
   - **中文顶刊（《自动化学报》《机器人》《计算机学报》《软件学报》）**：默认 `zh_acta_mono`（黑白印刷基准）或 `zh_acta_classic`（经典黑/深蓝/暗红/墨绿）；字体 **宋体 (`SimSun`) + `Times New Roman`**（严禁微软雅黑）；坐标轴用**国标斜杠单位**（如 `$t\ /\ \mathrm{s}$`、`成功率/%`、`位置误差/mm`）；**中英文双语图题/表题**。
   - **英文顶刊（*IEEE T-RO / TPAMI / IJRR / Automatica*）**：默认 `en_ieee_tro_classic`（`Times New Roman`、单栏 `85 mm` / 双栏 `178 mm`、四边封口、内向刻度、括号单位）。
   - **Science Robotics / Nature MI**：选用 `en_science_robotics`（`Arial/Helvetica`、简洁高对比科研色盘）。

---

## 2. 分支 A：研究性论文 (`paper_type = research`) 锚定路由表

| 研究论文场景 | 锚定经典图型 & 2015–2022 参照标本 | 调用引擎函数 | 配套经典三线表 |
| :--- | :--- | :--- | :--- |
| **系统总体架构 / 控制闭环 / VLA 管道** | 直角工程框图（参照 `AAS2019_LiuManip_p2.png` 图 2、`IEEE_TRO_Manip_2021_2_p6.png` Fig. 2） | `tikz_visio_diagrams.render_classic_block_diagram()` | 网络/控制器超参数配置表（可置附录） |
| **RL 多随机种子训练曲线 / 收敛 / 扩展律** | 封口多曲线 ±SD 阴影/误差棒图（参照 `IEEE_TPAMI_Survey_2021_1_p10.png`、`TRO2022_POMDP_Survey_p4.png`） | `origin_matlab_plots.plot_classic_line_curve()` | 主实验 SOTA 对比表（`↑/↓`、`**最佳**`、`__次佳__`、`highlight_rows` 分隔 Ours） |
| **消融实验 / 多任务真机与仿真成功率对比** | 封口黑色细边黑白纹理分组柱状图 | `origin_matlab_plots.plot_classic_grouped_bar()` | 模块消融表（左侧 `√/×` 开关列 + 指标列 + 相对增量 $\Delta$） |
| **机器人参考–实测轨迹与跟踪误差** | 封口上下双联轨迹+误差图（参照 `AAS2022_HuangImit_p5.png` 图 5–6） | `origin_matlab_plots.plot_classic_trajectory_dual()` | 多工况/真机实验定量误差与成功率表 |
| **精度–延迟 / 性能–计算量权衡** | 封口帕累托前沿散点图（空心/实心经典标记 + 虚线前沿） | `origin_matlab_plots.plot_classic_pareto_scatter()` | 参数量/FLOPs/延迟/显存效率对比表（注明硬件与精度） |
| **混淆矩阵 / 跨任务迁移 / 注意力矩阵** | 单色经典灰度或深蓝封口矩阵热力图（禁用 `jet`/`rainbow`） | `origin_matlab_plots.plot_classic_heatmap()` | 细粒度分类/分任务结果表 |

---

## 3. 分支 B：综述论文 (`paper_type = survey`) 锚定路由表

| 综述论文场景 | 锚定经典图型 & 2015–2022 参照标本 | 调用引擎函数 | 配套综述三线表 |
| :--- | :--- | :--- | :--- |
| **领域方法总分类体系（综述核心门面图）** | **首选（门面级）**：层级视觉编码框图式分类树（`rx=0` 三阶字号/灰度/线宽 + 左侧子方向与右侧文献对齐切分列，彻底消除参差短横线）；**极简备选**：无框宋体括号树（仅用于简单 2 级小图） | `tikz_visio_diagrams.render_classic_hierarchical_taxonomy()`（首选） / `render_classic_bracket_tree()` | — |
| **核心范式机制对比 / 闭环更新与复测评测协议** | Visio/TikZ 直角模块化框图 + 虚线子系统框 + 浅灰/45°斜线区分 + 工程对比括号（`AAS2019_LiuManip_p2.png` 图 2、`IEEE_TRO_Manip_2021_2_p6.png` Fig. 2） | `tikz_visio_diagrams.render_classic_block_diagram()` | **横向方法特性对比大表**（41.4% 综述表型，含范式、更新对象、`√/○/×` 矩阵与文献号） |
| **跨阶段保持 / 持续学习退化实证汇总** | 封口经典折线图（空心/实心标记 + 精确数值标注，禁用花哨博客斜率图） | `origin_matlab_plots.plot_classic_line_curve()` | 阶段化评测条件与指标对照表 |
| **多文献失败归因 / 辅助撤除 / 人工代价定量汇总** | 封口经典黑白纹理分组柱状图或双联柱图（禁用棒棒糖/发散条网页图） | `origin_matlab_plots.plot_classic_grouped_bar()` | 跨文献定量指标汇总与实验边界三线表 |

---

## 4. 分支 C：硕博学位论文 (`paper_type = thesis`) 补充原则

- 版面为单栏满幅（约 `145–150 mm`），优先选用 **`zh_acta_mono`** 确保黑白打印 100% 清晰；
- 所有框图与分类树同步交付 **原生可编辑 `.pptx`**（或矢量嵌入 Word），严禁破坏原学位论文页眉页脚、标题样式与正文纯黑字体；
- 论文整体技术路线图请联动调用 `tech-roadmap` 技能。

---

## 5. 风格预设速查 (`style_config.json`)

通过 `engines.style_core.apply_academic_style("cs-ai-robotics", lang=..., preset=...)` 调用：
1. **`zh_acta_mono`**（中文默认）：《自动化学报》/《机器人》/《计算机学报》黑白印刷经典版（`SimSun` + `Times New Roman`，四边封口，内向刻度，黑白灰度+纹理）。
2. **`zh_acta_classic`**（中文彩版）：同上字体与封口轴，采用高对比经典科研色（`#000000`, `#003399`, `#C00000`, `#1E6B3A`），严禁莫兰迪浅色与微软雅黑。
3. **`en_ieee_tro_classic`**（英文默认）：*IEEE T-RO / TPAMI / IJRR / Automatica* 经典衬线封口版（`Times New Roman` + STIX math，内向刻度，直角黑框图例）。
4. **`en_science_robotics`**（Nature/Science 轨）：*Science Robotics / Nature MI* 无衬线精简版（`Arial/Helvetica`）。

---

## 6. 本分支审稿高频雷区 (Reviewer Red Flags)

1. **严禁“AI 感 / 网页 UI”外壳**：禁止外层浅灰圆角大卡片、粗实色标题栏、大圆角胶囊、莫兰迪浅粉/薄荷绿、微软雅黑与装饰图标。
2. **严禁 RL 训练曲线漏画多随机种子不确定度**：必须报告种子数并绘制 `Mean ± SD` 或 `95% CI` 阴影带/误差棒。
3. **严禁 SOTA 表缺 `↑/↓` 箭头及最佳/次佳标注**；严禁热力图用 `jet/rainbow` 伪彩。
4. **严禁中文学报遗漏英文双语图题/表题**，严禁坐标轴写英文括号单位代替国标斜杠单位（如必须写 `$t\ /\ \mathrm{s}$`、`成功率/%`）。
5. **严禁综述分类树塞入大段正文**，每项保持精炼短语 + 精确文献号 `[x]`，并与论文真实引用严格一致。
