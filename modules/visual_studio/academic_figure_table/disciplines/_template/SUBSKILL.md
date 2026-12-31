# <学科名称> 子技能模板 v2.0 (`disciplines/_template/`)

> **v2.0 接入硬门槛**：创建新学科分支前，必须完成以下两项实证准备工作：
> 1. **2015–2022 正式出版顶刊标本库 (`reference_specimens/`)**：真实下载并视觉拆解该学科 2015–2022 年经同行评审正式出版的国内外旗舰期刊原图（避开 2023+ 未审稿网页信息图），量测真实边框、线宽、字体、刻度、图例与纹理参数，写入 `empirical_2015_2022_report.md`；
> 2. **文献图表密度实证统计 (`empirical_report.md`)**：统计 ≥ 300 篇该学科国内外权威论文的图表数量、高频图型、表格结构与审稿规范。

---

## 1. 学科视觉基因与 2015–2022 标本摘要
- **正式标本期刊**：中文（...）；英文（...）
- **实证统计规模**：$N =$ ___ 篇；篇均 ___ 图 + ___ 表
- **反 AI 感合规声明**：完全遵循主控 [anti_ai_classic_standards.md](../../references/anti_ai_classic_standards.md)，严禁圆角大卡片、莫兰迪浅色与微软雅黑 UI 字体。

---

## 2. 按论文类型锚定的经典画法路由表

### 2.1 研究性论文 (`paper_type = research`)
| 数据/表达场景 | 锚定经典图型 & 2015–2022 参照标本 | 调用共享引擎 (`engines/`) | 配套经典三线表 |
| :--- | :--- | :--- | :--- |
| 场景 1 | ... | `origin_matlab_plots.*` / `tikz_visio_diagrams.*` | ... |

### 2.2 综述论文 (`paper_type = survey`)
| 综述场景 | 锚定经典图型 & 2015–2022 参照标本 | 调用共享引擎 (`engines/`) | 配套综述三线表 |
| :--- | :--- | :--- | :--- |
| 领域分类体系 | 无框宋体括号树 / 紧凑直角矩形树 | `tikz_visio_diagrams.render_classic_bracket_tree()` | 方法特性横向对比大表 |

### 2.3 学位论文 (`paper_type = thesis`)
- 单栏满幅、黑白打印兼容、原生可编辑优先、严禁改动原稿排版。

---

## 3. 中英文经典预设 (`style_config.json`)
- 中文默认黑白印刷版：`zh_classic_mono`（`SimSun` + `Times New Roman`，四边封口，内向刻度）
- 中文经典彩版：`zh_classic_color`（`SimSun` + `Times New Roman`，黑/深蓝/暗红/墨绿）
- 英文顶刊默认：`en_classic_default`

---

## 4. 学科审稿高频雷区 (Reviewer Red Flags)
1. ...
