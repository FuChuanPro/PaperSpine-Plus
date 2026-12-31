# 中英文双语学术制图与三线表通用排版规范（v2.0 经典科研版）

## 1. 字体系统与回退链 (Bilingual Font Strategy)

| 场景模式 | 中文主体字体 | 英文与数字字体 | Matplotlib 推荐回退链 | SVG/CSS 字体栈 | 适用刊物 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **中文顶刊·经典黑白/彩图版 (`zh_journal_mono` / `zh_journal_classic`)** | **宋体 (`SimSun`)** | **Times New Roman** | `["SimSun", "Times New Roman", "STSong", "DejaVu Serif"]` | `'Times New Roman', 'SimSun', serif` | 《自动化学报》《机器人》《计算机学报》《软件学报》《体育科学》及硕博学位论文 |
| **英文 IEEE / Elsevier 工程顶刊 (`en_ieee_elsevier`)** | — | **Times New Roman** | `["Times New Roman", "DejaVu Serif"]` | `'Times New Roman', serif` | *IEEE T-RO*, *TPAMI*, *IJRR*, *Automatica*, *RA-L*, Elsevier |
| **英文 Nature / Science / 医学体育 (`en_nature_science`)** | — | **Arial / Helvetica** | `["Arial", "Helvetica", "DejaVu Sans"]` | `'Arial', 'Helvetica', sans-serif` | *Science Robotics*, *Nature MI*, *BJSM*, *MSSE*, *JSHS* |

> **关键防踩坑细节**：
> 1. **禁用微软雅黑 UI 字体**：微软雅黑是屏幕界面无衬线字体，放入中文宋体排版期刊会产生强烈“AI / PPT 感”，v2.0 全面改用 **宋体 (`SimSun`) + `Times New Roman`**。
> 2. **零字形警告配置**：Matplotlib 中将 `"SimSun"` 置于 `"Times New Roman"` 之前并设置 `axes.unicode_minus = False` + `mathtext.fontset = "stix"`；轴标题中的斜体数学变量用 Mathtext（如 `r"$t\ /\ \mathrm{s}$"`），可同时实现中文宋体 + 英文/数学 Times 风格且零缺字警告。
> 3. **SVG 与矢量字体嵌入**：PDF/PS 导出强制 `pdf.fonttype = 42`、`ps.fonttype = 42`；SVG 框图由无头 Chrome (`--headless=new --disable-gpu --print-to-pdf`) 编译 1:1 物理毫米矢量 PDF，再由 PyMuPDF 光栅化为 600 DPI PNG。

---

## 2. 物理栏宽与分辨率标准 (Column Width & DPI)

| 版面类型 | 中文双栏学报实测 | 英文 IEEE / SCI 标准 | 适用场景 | 最低分辨率 |
| :--- | :--- | :--- | :--- | :--- |
| **单栏图 (`single`)** | **66–72 mm** | **85 mm** (3.35 in) | 单变量曲线、小框图、Bland-Altman、局部对比图 | 线图/组合图 ≥ 600 DPI；位图 ≥ 300 DPI |
| **1.5 栏图 (`one_half`)** | **105–120 mm** | **120–128 mm** | 双子图对比、森林图、中等复杂度闭环图 | ≥ 600 DPI |
| **通栏双栏图 (`double`)** | **145–150 mm** | **175–178 mm** | 综述分类树、多子系统工程框图、多面板定量汇总图 | ≥ 600 DPI |

- **最终成图字号规范**：按实际物理毫米宽度直接设定画布（严禁先画大画布再硬缩），图内文字在印刷实寸下保持 **7.0–9.0 pt**。
- **子图编号规范**：
  - **《自动化学报》/ IEEE 工程轨**：小写圆括号 `(a)` `(b)` `(c)` 常规字重居中置于每幅子图**横轴正下方**；
  - **Nature / Science / BJSM 轨**：加粗无衬线大写 `A` `B` `C`（10–11 pt）置于面板左上角外部对齐。

---

## 3. 物理量、单位与统计学符号规范

### 3.1 坐标轴与表头单位写法差异
- **中文权威期刊（严格遵循 GB 3100–3102 国标）**：采用 **“物理量/单位”** 斜杠分隔；复合单位用圆括号括起：
  - 推荐：`$t\ /\ \mathrm{s}$`、`成功率/%`、`位置误差/mm`、`最大摄氧量/(mL·kg⁻¹·min⁻¹)`
  - 避免：`成功率 (%)`（英文写法混入中文刊）或 `mL/kg/min`（双重斜杠）。
- **英文 SCI/IEEE/SSCI**：物理量后接圆括号 SI 指数单位（如 `Time (s)`、`Success Rate (%)`、`VO₂max (mL·kg⁻¹·min⁻¹)`）。

### 3.2 正斜体规则
- **必须斜体**：数学与统计学变量符号，如 $s_t, a_t, r_t, \pi_\theta, t, p, F, r, R^2, n, N, d, g, \eta_p^2, \beta$。
- **必须正体**：国际单位制单位（`kg, m, s, ms, mm, Hz, %`）、算法/方法专有名词缩写（`VLA, RL, CLARE, ReSkill, BMI, EMG`）。

---

## 4. 经典学术三线表通用规范 (Three-Line Table Standard)

1. **严格三线无竖线**：顶线 `1.5 pt`、栏目线 `0.75 pt`、底线 `1.5 pt`（跨列分组线 `0.5 pt`）；**零竖线、零斜线、默认纯白无花哨底纹**。
2. **双语表题置顶**：中文权威工程/信息学报强制要求中英文双语表题置顶（如 `表 1  ...` + `Tab. 1  ...`）；开启 Word `tblHeader` 跨页重复表头与 `cantSplit` 防行内断页。
3. **有效位数与指标标注**：首列左对齐，数值列居中对齐，同列有效小数位数严格统一；主实验 SOTA 表表头标注 `↑/↓` 且**粗体最佳 + 下划线次佳**。
4. **表注置底 & 可编辑交付**：底线下方给出完整缩写与符号表注；同步交付可编辑 `.docx`、LaTeX `booktabs` `.tex` 与 `.md`。
