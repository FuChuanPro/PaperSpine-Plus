# 路线图 JSON 规格（render_roadmap.py）

```jsonc
{
  "name": "输出文件名（不含扩展名）",
  "title": "图上方大标题（嵌入论文时通常留空）",
  "theme": "agronomy:agri_green",      // 内置: default / mono；学科主题: <学科>:<主题>
  "width_mm": 160,                      // 版芯宽度
  "caption": "图1-1 技术路线图",         // 仅当 embed_caption=true 时画进图里
  "embed_caption": false,
  "panel": true,                         // false = 阶段不画浅色底板
  "label_horizontal": false,             // true = 阶段条文字横排（适合短标签）
  // 可选尺寸覆盖: fs_body fs_head fs_stage fs_title fs_side label_w side_w stage_gap row_gap col_gap radius arrow_px
  "stages": [
    {
      "label": "提出问题",               // 左侧阶段条文字
      "side": "第1章",                   // 右侧章节列（\n 换行）；任一阶段有 side 才会出现这一列
      "connect_next": true,              // 是否自动连到下一阶段首行
      "label_next": "",                  // 阶段间连线的标签
      "rows": [ [节点, 节点], {"nodes": [节点], "connect_next": false, "label_next": "", "gap": "4mm"} ]
    }
  ],
  "edges": [ ["源id", "目标id", {"route": "down|right|left|h", "style": "dashed", "label": "验证", "offset": 10}] ]
}
```

## 节点
| 字段 | 说明 |
|---|---|
| `id` | 需要显式连线时才填写 |
| `text` | 框标题；有 `items` 时显示为带底色的表头 |
| `items` | 条目列表；`items_layout`: `list`（默认）/ `grid2`（双列）/ `inline`（用分号连成一段） |
| `note` | 小字补充（方法、软件、样本量） |
| `kind` | `box`（默认）/ `key`（重点：科学问题、结论）/ `result`（阶段结果）/ `data`（虚线框：数据、材料）/ `hyp`（假说）/ `round`（圆角框）/ `plain`（无框文字） |
| `w` | 同一行中的宽度权重（flex），默认 1 |
| `align` | `center` / `left` |

## 容器（研究内容模块）
节点中带 `rows` 时即为容器：`{"title":"研究内容一","rows":[[...],[...]],"solid":false,"connect":true}`。容器内部的行同样会自动连线。

## 自动连线规则
- 相邻两行之间：1→n 扇出，n→1 汇聚，n→n 且竖直对齐时画直线；其余情况走“总线”。
- 阶段之间：上一阶段最后一行连到下一阶段第一行。
- 关闭自动连线：在行上设 `connect_next:false`，或在阶段上设 `connect_next:false`。

## 行内标记
`_{下标}`、`^{上标}`、`*斜体*`、`**粗体**`，`[[不换行片段]]`（用于数值+单位）。
例：`NO_{3}^{-}-N`、`*P*_{n}`、`[[N 240 kg·hm^{-2}]]`。
