---
name: tech-roadmap
description: >-
  Read a thesis or paper (本科/硕士/博士学位论文、开题报告、期刊论文), identify its discipline and
  sub-field, then draw a whole-paper technical roadmap (技术路线图) in that discipline's conventional
  visual style. Outputs high-DPI PNG, vector PDF and editable HTML, in color and black-and-white versions.
  Use whenever the user asks for 技术路线图, 研究路线图, 研究框架图, technical roadmap, research
  framework/flow diagram of a paper.
---

# 技术路线图工作室（Tech Roadmap Studio）

架构：**总控路由 → 学科子技能（画法知识） → 通用渲染引擎（JSON → 图）**。
学科画法写在 `disciplines/<学科>/SUBSKILL.md`，配色/字号/密度写在对应的 `style.json`。

## 标准流程

### Step 1 读论文，建立档案
- 读取用户提供的论文（docx 用 python-docx，PDF 用 fitz/PyMuPDF 提取文本；只看标题、摘要、关键词、目录、绪论末节、材料方法、各结果章标题、结论）。
- 判断四项内容：**学科**、**子方向**、**学位层级**（本科/硕士/博士/期刊）、**章节结构**。判断依据见 [discipline_router.md](references/discipline_router.md)。
- 在交付说明中写出判断结果和依据，判断不确定时问用户。

### Step 2 加载学科子技能
| 学科 `discipline` | 状态 | 入口 |
|---|---|---|
| `agronomy` 农学（作物、植保、资环、园艺、种子、智慧农业、农业生态） | v0.1 已上线 | [SUBSKILL.md](disciplines/agronomy/SUBSKILL.md) |
| `management` 管理学（工商管理、会计/财务、MBA/MPAcc、公共管理/MPA、管理科学与工程、农林经管） | v0.1 已上线 | [SUBSKILL.md](disciplines/management/SUBSKILL.md) |
| `sports-science` 体育学（体育人文社科、全民健身、体育产业、运动训练、体育教学、运动人体科学） | v0.1 已上线 | [SUBSKILL.md](disciplines/sports-science/SUBSKILL.md) |
| 其他学科 | 未建 | 按 [_template](disciplines/_template/SUBSKILL.md) 新建 |

**不要臆造学科风格。** 如果学科还没有子技能，先告诉用户，然后按模板学习并新建。

### Step 3 提炼内容卡片
按子技能“从论文中提炼内容”一节逐项抽取，写入 `scratch/` 或项目输出目录下的 `<论文名>_content.md`（问题、试验/数据、研究内容 × 指标、方法、结论、章节映射）。**所有内容必须来自论文原文，不得编造处理、指标或结论。**

### Step 4 选版式并写 JSON 规格
- 按子技能的“学位层级差异”和“版式原型”选择 A/B/C/D 型。
- 按 [spec_format.md](references/spec_format.md) 编写 `<论文名>_roadmap.json`；主题用 `"<学科>:<主题名>"`（例如 `agronomy:agri_green`）。

### Step 5 渲染
```
python .agents/skills/tech-roadmap/scripts/render_roadmap.py <spec.json> -o <输出目录>
python .agents/skills/tech-roadmap/scripts/render_roadmap.py <spec.json> -o <输出目录> --formats png,pdf --theme agronomy:mono
```
- 依赖：Python + playwright + 本机 Chrome/Edge（引擎自动选用其中一个）。
- 注意：工作区路径含中文，沙箱内可能无法访问，必要时用 BypassSandbox 运行渲染命令。
- 默认输出 **PPTX（标准 OOXML 原生可编辑矢量形状、文本框与连接线，确保在 Microsoft Office 与 WPS Office 中均可直接双击改字、调色、拖动排版，也可全选复制粘贴至 Word/WPS 文字中继续编辑）**、PNG（scale 5，约 480 dpi）、PDF（矢量）、HTML。

### Step 6 视觉自检（必须执行）
用 `read_file` 查看 PNG，逐项检查：文字截断或不当换行、箭头穿过方框或交叉、并列框高度失衡、留白过大、字号太小、黑白版可读性。然后对照子技能的“常见错误”清单检查，发现问题就改 JSON 重新渲染。

### Step 7 交付
交付彩色版和黑白版的文件路径、图题建议（如“图 1-1 技术路线图”）、学科/子方向/层级判断依据、所选版式说明，以及“路线图与正文对应关系”的简表。

## 参考
- [spec_format.md](references/spec_format.md)：JSON 规格说明
- [discipline_router.md](references/discipline_router.md)：学科判定
- [examples/](examples/)：样例规格与输出
