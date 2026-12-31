#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
技术路线图渲染引擎 (Technical Roadmap Renderer)

JSON 规格 -> HTML/CSS 版式 -> 无头 Chrome -> 高分辨率 PNG + 矢量 PDF (+ 可编辑 HTML)

用法:
    python render_roadmap.py spec.json -o out_dir [--formats png,pdf,html] [--scale 5] [--theme mono]

规格说明见 ../references/spec_format.md
"""
import argparse
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------- themes
BASE_THEMES = {
    # 中性默认
    "default": {
        "stage_bg": "#33566E", "stage_fg": "#FFFFFF",
        "panel_bg": "#F3F6F8", "panel_border": "#B9C7D1",
        "box_bg": "#FFFFFF", "box_border": "#5B7A8F", "box_fg": "#1A1A1A",
        "head_bg": "#DCE6EC", "key_bg": "#FBEBD9", "key_border": "#C8702A",
        "group_border": "#7F98A8", "group_bg": "#FAFCFD", "group_title_bg": "#33566E", "group_title_fg": "#FFFFFF",
        "arrow": "#3D5566", "side_fg": "#33566E", "side_border": "#7F98A8",
        "result_bg": "#E4ECF1", "data_bg": "#FFFFFF",
    },
    "mono": {
        "stage_bg": "#FFFFFF", "stage_fg": "#000000", "stage_border": "#000000",
        "panel_bg": "#FFFFFF", "panel_border": "#7A7A7A",
        "box_bg": "#FFFFFF", "box_border": "#000000", "box_fg": "#000000",
        "head_bg": "#E8E8E8", "key_bg": "#FFFFFF", "key_border": "#000000",
        "group_border": "#000000", "group_bg": "#FFFFFF", "group_title_bg": "#FFFFFF", "group_title_fg": "#000000",
        "arrow": "#000000", "side_fg": "#000000", "side_border": "#000000",
        "result_bg": "#F2F2F2", "data_bg": "#FFFFFF",
        "key_border_width": "1.6pt",
    },
}


def load_theme(name):
    """主题可以是内置名, 也可以来自 disciplines/*/style.json 的 themes 字段 (形如 agronomy:agri_green)."""
    if name in BASE_THEMES:
        return dict(BASE_THEMES[name])
    if ":" in name:
        disc, tname = name.split(":", 1)
        path = os.path.join(SKILL_ROOT, "disciplines", disc, "style.json")
        with open(path, encoding="utf-8") as f:
            style = json.load(f)
        t = dict(BASE_THEMES["default"])
        if tname == "mono":
            t = dict(BASE_THEMES["mono"])
        t.update(style["themes"][tname])
        return t
    raise SystemExit(f"未知主题: {name}")


# ---------------------------------------------------------------- html builders
def esc(s):
    return html.escape(str(s), quote=True)


def rich(s):
    """极简行内标记: _{下标} ^{上标} *斜体* **粗体** —— 仅用于作物学/化学符号 (如 NO_{3}^{-}-N, *P*_{n})."""
    import re
    t = esc(s)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = re.sub(r"_\{(.+?)\}", r"<sub>\1</sub>", t)
    t = re.sub(r"\^\{(.+?)\}", r"<sup>\1</sup>", t)
    t = re.sub(r"\[\[(.+?)\]\]", r'<span class="nw">\1</span>', t)  # [[不换行片段]]
    return t


_auto_id = [0]


def nid(node):
    if "id" not in node:
        _auto_id[0] += 1
        node["id"] = f"n{_auto_id[0]}"
    return node["id"]


def render_node(node):
    """节点: box / group(含 rows 的容器)。"""
    i = nid(node)
    kind = node.get("kind", "box")
    flex = node.get("w", 1)
    style = f"flex:{flex} 1 0;"
    if node.get("minw"):
        style += f"min-width:{node['minw']};"
    if "rows" in node:  # group container
        inner = render_rows(node["rows"], node.get("connect", True), i)
        title = node.get("title", "")
        t_html = f'<div class="gtitle">{rich(title)}</div>' if title else ""
        cls = "group" + (" solid" if node.get("solid") else "")
        return f'<div class="{cls}" id="{i}" style="{style}">{t_html}<div class="ginner">{inner}</div></div>'

    title = node.get("text", node.get("title", ""))
    items = node.get("items", [])
    layout = node.get("items_layout", "list")  # list | inline | grid2
    parts = []
    if title:
        hcls = "bhead" if items else "bonly"
        parts.append(f'<div class="{hcls}">{rich(title)}</div>')
    if items:
        if layout == "inline":
            parts.append('<div class="bitems inline">' + "；".join(rich(x) for x in items) + "</div>")
        else:
            cls = "bitems grid2" if layout == "grid2" else "bitems"
            lis = "".join(f"<li>{rich(x)}</li>" for x in items)
            parts.append(f'<ul class="{cls}">{lis}</ul>')
    note = node.get("note")
    if note:
        parts.append(f'<div class="bnote">{rich(note)}</div>')
    align = node.get("align", "center" if not items else "left")
    hi = " has-items" if items else ""
    return (f'<div class="box k-{kind} a-{align}{hi}" id="{i}" style="{style}">' + "".join(parts) + "</div>")


def render_rows(rows, connect, owner):
    out = []
    for r_i, row in enumerate(rows):
        if isinstance(row, dict) and "nodes" in row:
            nodes, opts = row["nodes"], row
        else:
            nodes, opts = row, {}
        gap = opts.get("gap", None)
        st = f' style="gap:{gap}"' if gap else ""
        ids = [nid(n) for n in nodes]
        cells = "".join(render_node(n) for n in nodes)
        conn = "1" if (connect and opts.get("connect_next", True)) else "0"
        lab = esc(opts.get("label_next", ""))
        out.append(f'<div class="row" data-owner="{owner}" data-ids="{" ".join(ids)}" '
                   f'data-connect="{conn}" data-label="{lab}"{st}>{cells}</div>')
    return "".join(out)


CSS = r"""
@page { margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #fff; }
body { font-family: "Times New Roman", "SimSun", "宋体", serif; color: var(--box_fg);
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
#canvas { position: relative; width: var(--W); padding: var(--pad); background:#fff; }
.title { font-family: "Times New Roman","SimHei","黑体",sans-serif; text-align:center;
         font-size: var(--fs_title); font-weight: bold; margin-bottom: 3mm; letter-spacing: .5pt; }
.stage { display:flex; align-items: stretch; margin-bottom: var(--stage_gap); position: relative; }
.stage:last-child { margin-bottom: 0; }
.slabel { flex: 0 0 var(--label_w); background: var(--stage_bg); color: var(--stage_fg);
          border: var(--stage_bw) solid var(--stage_border); border-radius: var(--r);
          display:flex; align-items:center; justify-content:center;
          font-family:"Times New Roman","SimHei","黑体",sans-serif; font-weight:bold; font-size: var(--fs_stage);
          writing-mode: vertical-rl; text-orientation: upright; letter-spacing: 1.2pt; padding: 1.5mm 0; line-height: 1.15; }
.slabel.h { writing-mode: horizontal-tb; letter-spacing: .5pt; text-align:center; padding: 1mm; }
.spanel { flex: 1 1 auto; margin-left: 2mm; background: var(--panel_bg);
          border: .6pt dashed var(--panel_border); border-radius: var(--r); padding: 2.2mm 2.4mm; min-width:0;
          display:flex; flex-direction:column; justify-content:center; }
.stage.nopanel .spanel { background: transparent; border-color: transparent; padding: 0 0; }
.sside { flex: 0 0 var(--side_w); margin-left: 2mm; display:flex; align-items:center; justify-content:center;
         border-left: .9pt solid var(--side_border); color: var(--side_fg); font-size: var(--fs_side);
         font-family:"Times New Roman","SimHei","黑体",sans-serif; text-align:center; padding-left: 1.2mm; line-height:1.35; }
.row { display:flex; gap: var(--col_gap); align-items: stretch; margin-bottom: var(--row_gap); }
.row:last-child { margin-bottom: 0; }
.box { background: var(--box_bg); border: var(--bw) solid var(--box_border); border-radius: var(--r);
       padding: 1.1mm 1.6mm; font-size: var(--fs_body); line-height: 1.38; min-width: 0;
       display:flex; flex-direction:column; justify-content:center; }
.box.a-center { text-align:center; }
.box.has-items { justify-content: flex-start; }
.box.has-items .bitems { flex: 1 1 auto; display:flex; flex-direction:column; justify-content:center; }
.box.has-items .bitems.grid2 { display:grid; align-content:center; }
.nw { white-space: nowrap; }
.bhead { font-family:"Times New Roman","SimHei","黑体",sans-serif; font-weight:bold; font-size: var(--fs_head);
         text-align:center; background: var(--head_bg); margin: -1.1mm -1.6mm 1mm -1.6mm; padding: .9mm 1.2mm;
         border-bottom: .5pt solid var(--box_border); border-radius: var(--r) var(--r) 0 0; }
.bonly { font-size: var(--fs_head); }
.k-main .bonly, .k-key .bonly { font-family:"Times New Roman","SimHei","黑体",sans-serif; font-weight:bold; }
.bitems { list-style: none; }
.bitems li { position: relative; padding-left: 0; margin-bottom: .7mm; }
.bitems li:last-child { margin-bottom: 0; }
.show-bullets .bitems li { padding-left: 2.6mm; }
.show-bullets .bitems li::before { content: "•"; position:absolute; left: .4mm; }
.bitems.grid2 { display:grid; grid-template-columns: 1fr 1fr; column-gap: 2mm; }
.bitems.inline { text-align: justify; }
.bnote { font-size: var(--fs_small); margin-top: .6mm; opacity: .85; text-align:center; }
.k-key { background: var(--key_bg); border-color: var(--key_border); border-width: var(--key_bw); }
.k-key .bhead { background: transparent; border-bottom-color: var(--key_border); }
.k-result { background: var(--result_bg); }
.k-data { border-style: dashed; background: var(--data_bg); }
.k-hyp { border-radius: 4mm; border-style: double; border-width: 2.2pt; }
.k-plain { border-color: transparent; background: transparent; }
.k-round { border-radius: 3.5mm; }
.group { border: .8pt dashed var(--group_border); border-radius: var(--r); background: var(--group_bg);
         padding: 1.6mm 1.6mm; min-width:0; display:flex; flex-direction:column; }
.group.solid { border-style: solid; }
.gtitle { align-self: center; background: var(--group_title_bg); color: var(--group_title_fg);
          font-family:"Times New Roman","SimHei","黑体",sans-serif; font-weight:bold; font-size: var(--fs_head);
          padding: .5mm 3mm; border-radius: var(--r); margin: -0.2mm 0 1.6mm 0; text-align:center;
          border: .6pt solid var(--group_title_border); }
.ginner { display:flex; flex-direction:column; flex: 1 1 auto; justify-content: space-between; }
sub, sup { font-size: 70%; line-height: 0; }
.caption { text-align:center; font-size: var(--fs_caption); margin-top: 3mm; }
.caption .cn { font-family: "Times New Roman","SimSun","宋体",serif; }
.caption .en { display:block; margin-top: .6mm; }
#wires { position:absolute; left:0; top:0; pointer-events:none; overflow: visible; }
.elabel { font-size: var(--fs_small); fill: var(--arrow); paint-order: stroke; stroke: #fff; stroke-width: 3px; stroke-linejoin: round; }
"""

JS = r"""
(function(){
  const cv = document.getElementById('canvas');
  const svg = document.getElementById('wires');
  const NS = 'http://www.w3.org/2000/svg';
  const C = getComputedStyle(document.documentElement);
  const color = C.getPropertyValue('--arrow').trim();
  const aw = parseFloat(C.getPropertyValue('--arrow_px')) || 1.4;
  svg.setAttribute('width', cv.offsetWidth); svg.setAttribute('height', cv.offsetHeight);
  const defs = document.createElementNS(NS,'defs');
  const ms = 4.6*aw;
  defs.innerHTML = `<marker id="ah" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="${ms}" markerHeight="${ms}"
     markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0.6 L10,5 L0,9.4 z" fill="${color}"/></marker>`;
  svg.appendChild(defs);
  const cr = cv.getBoundingClientRect();
  function R(id){ const e=document.getElementById(id); if(!e) return null; const r=e.getBoundingClientRect();
     return {l:r.left-cr.left, r:r.right-cr.left, t:r.top-cr.top, b:r.bottom-cr.top, cx:(r.left+r.right)/2-cr.left, cy:(r.top+r.bottom)/2-cr.top}; }
  function path(d, arrow, dash){ const p=document.createElementNS(NS,'path'); p.setAttribute('d',d);
     p.setAttribute('fill','none'); p.setAttribute('stroke',color); p.setAttribute('stroke-width',aw);
     p.setAttribute('stroke-linejoin','miter'); if(arrow) p.setAttribute('marker-end','url(#ah)');
     if(dash) p.setAttribute('stroke-dasharray', `${3*aw},${2.2*aw}`); svg.appendChild(p); }
  function label(x,y,txt,vert){ if(!txt) return; const t=document.createElementNS(NS,'text');
     t.setAttribute('class','elabel'); t.textContent=txt;
     if(vert){ t.setAttribute('x',x); t.setAttribute('y',y); t.setAttribute('writing-mode','tb'); t.setAttribute('text-anchor','middle');
               t.setAttribute('style','writing-mode:vertical-rl;letter-spacing:1px'); }
     else { t.setAttribute('x',x+3); t.setAttribute('y',y); t.setAttribute('dominant-baseline','middle'); }
     svg.appendChild(t); }
  // 源集合 S -> 目标集合 T 的“总线”连接 (正交折线)
  function bus(S, T, lab, dash){
    S = S.map(R).filter(Boolean); T = T.map(R).filter(Boolean); if(!S.length||!T.length) return;
    const sb = Math.max(...S.map(s=>s.b)), tt = Math.min(...T.map(t=>t.t));
    if (tt <= sb) return;
    // 一对一 且 x 对齐: 直线
    if (S.length===T.length && S.length>1) {
      let aligned = S.every((s,k)=>Math.abs(s.cx-T[k].cx)<3);
      if (aligned) { S.forEach((s,k)=>path(`M${s.cx},${s.b} L${s.cx},${T[k].t}`, true, dash)); label(S[0].cx, (sb+tt)/2, lab); return; }
      // 不对齐时退化为总线汇流（避免难看的错位折线）
    }
    if (S.length===1 && T.length===1) {
      const s=S[0], t=T[0];
      if (Math.abs(s.cx-t.cx)<3 || (t.l<s.cx && s.cx<t.r && s.l<t.cx && t.cx<s.r)) {
        const x = Math.abs(s.cx-t.cx)<3 ? s.cx : (Math.max(s.l,t.l)+Math.min(s.r,t.r))/2;
        path(`M${x},${s.b} L${x},${t.t}`, true, dash); label(x,(sb+tt)/2,lab); return; }
      const ym=(sb+tt)/2; path(`M${s.cx},${s.b} L${s.cx},${ym} L${t.cx},${ym} L${t.cx},${t.t}`, true, dash); label(t.cx,(ym+tt)/2,lab); return;
    }
    const ym = (sb+tt)/2;
    const xs = S.map(s=>s.cx).concat(T.map(t=>t.cx));
    S.forEach(s=>path(`M${s.cx},${s.b} L${s.cx},${ym}`, false, dash));
    path(`M${Math.min(...xs)},${ym} L${Math.max(...xs)},${ym}`, false, dash);
    T.forEach(t=>path(`M${t.cx},${ym} L${t.cx},${t.t}`, true, dash));
    label((Math.min(...xs)+Math.max(...xs))/2, ym - 6, lab);
  }
  // 自动连接: 同一 owner 内相邻行; 阶段之间(最后一行 -> 下一阶段首行)
  const rows = Array.from(document.querySelectorAll('.row'));
  const byOwner = {};
  rows.forEach(r=>{ (byOwner[r.dataset.owner] = byOwner[r.dataset.owner]||[]).push(r); });
  Object.keys(byOwner).forEach(o=>{
    const rs = byOwner[o];
    for (let k=0;k<rs.length-1;k++){ if(rs[k].dataset.connect==='1') bus(rs[k].dataset.ids.split(' '), rs[k+1].dataset.ids.split(' '), rs[k].dataset.label); }
  });
  const stages = Array.from(document.querySelectorAll('.stage'));
  for (let k=0;k<stages.length-1;k++){
    if (stages[k].dataset.connect!=='1') continue;
    const a = byOwner[stages[k].id], b = byOwner[stages[k+1].id]; if(!a||!b) continue;
    bus(a[a.length-1].dataset.ids.split(' '), b[0].dataset.ids.split(' '), stages[k].dataset.label);
  }
  // 显式连线
  (window.EXTRA_EDGES||[]).forEach(e=>{
    const [from,to,opt={}] = e; const s=R(from), t=R(to); if(!s||!t) return;
    const dash = opt.style==='dashed'; const route = opt.route || (t.t > s.b ? 'down' : 'side');
    if (route==='down') { bus([from],[to],opt.label,dash); return; }
    if (route==='right' || route==='side') {   // 右侧回路 (反馈/验证)
      const x = Math.max(s.r,t.r) + (opt.offset||5);
      path(`M${s.r},${s.cy} L${x},${s.cy} L${x},${t.cy} L${t.r},${t.cy}`, true, dash); label(x,(s.cy+t.cy)/2,opt.label,true); return; }
    if (route==='left') { const x = Math.min(s.l,t.l) - (opt.offset||5);
      path(`M${s.l},${s.cy} L${x},${s.cy} L${x},${t.cy} L${t.l},${t.cy}`, true, dash); label(x,(s.cy+t.cy)/2,opt.label,true); return; }
    if (route==='h') { // 同一行水平
      if (t.l > s.r) path(`M${s.r},${s.cy} L${t.l},${s.cy}`, true, dash); else path(`M${s.l},${s.cy} L${t.r},${s.cy}`, true, dash);
      label((s.cx+t.cx)/2, s.cy-6, opt.label); return; }
  });
  document.body.setAttribute('data-ready','1');
})();
"""


def build_html(spec, theme):
    _auto_id[0] = 0
    W = spec.get("width_mm", 160)
    lay = {
        "--W": f"{W}mm", "--pad": spec.get("pad", "3mm"),
        "--fs_title": spec.get("fs_title", "12pt"), "--fs_stage": spec.get("fs_stage", "10.5pt"),
        "--fs_head": spec.get("fs_head", "9.5pt"), "--fs_body": spec.get("fs_body", "8.5pt"),
        "--fs_small": spec.get("fs_small", "7.5pt"), "--fs_side": spec.get("fs_side", "9pt"),
        "--fs_caption": spec.get("fs_caption", "10.5pt"),
        "--label_w": spec.get("label_w", "8mm"), "--side_w": spec.get("side_w", "13mm"),
        "--stage_gap": spec.get("stage_gap", "5.5mm"), "--row_gap": spec.get("row_gap", "4.5mm"),
        "--col_gap": spec.get("col_gap", "2.2mm"), "--r": spec.get("radius", "1.2mm"),
        "--bw": theme.get("box_border_width", "0.8pt"), "--key_bw": theme.get("key_border_width", "1.1pt"),
        "--stage_bw": "0.8pt" if "stage_border" in theme else "0pt",
        "--stage_border": theme.get("stage_border", theme["stage_bg"]),
        "--group_title_border": theme.get("group_title_border", theme["group_title_bg"] if theme["group_title_bg"] != "#FFFFFF" else "#000000"),
        "--arrow_px": str(spec.get("arrow_px", 1.5)),
    }
    for k, v in theme.items():
        lay[f"--{k}"] = v
    root = ":root{" + ";".join(f"{k}:{v}" for k, v in lay.items()) + "}"

    body = []
    if spec.get("title"):
        body.append(f'<div class="title">{rich(spec["title"])}</div>')
    has_side = any(s.get("side") for s in spec["stages"])
    for s_i, st in enumerate(spec["stages"]):
        sid = f"stage{s_i}"
        label = st.get("label", "")
        lcls = "slabel h" if st.get("label_horizontal") or spec.get("label_horizontal") else "slabel"
        label_html = f'<div class="{lcls}">{rich(label).replace(chr(10), "<br>")}</div>' if label or spec.get("label_w") != "0mm" else ""
        rows = render_rows(st["rows"], st.get("connect_internal", True), sid)
        side = ""
        if has_side:
            side = f'<div class="sside">{rich(st.get("side", "")).replace(chr(10), "<br>")}</div>' if st.get("side") else '<div class="sside" style="border-left-color:transparent"></div>'
        cls = "stage" + (" nopanel" if st.get("panel") is False or spec.get("panel") is False else "")
        conn = "1" if st.get("connect_next", True) else "0"
        body.append(f'<div class="{cls}" id="{sid}" data-connect="{conn}" data-label="{esc(st.get("label_next", ""))}">'
                    f'{label_html}<div class="spanel">{rows}</div>{side}</div>')
    cap = ""
    if spec.get("caption") and spec.get("embed_caption", False):
        cap = f'<div class="caption"><span class="cn">{rich(spec["caption"])}</span>'
        if spec.get("caption_en"):
            cap += f'<span class="en">{rich(spec["caption_en"])}</span>'
        cap += "</div>"
    edges = json.dumps(spec.get("edges", []), ensure_ascii=False)
    body_cls = "show-bullets" if spec.get("bullets", False) else ""
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{esc(spec.get('title', '技术路线图'))}</title><style>{root}{CSS}</style></head>
<body class="{body_cls}"><div id="canvas">{''.join(body)}{cap}<svg id="wires"></svg></div>
<script>window.EXTRA_EDGES={edges};</script><script>{JS}</script></body></html>"""


def _parse_rgb(css_color):
    import re
    if not css_color or css_color in ("transparent", "none"):
        return None
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)", css_color.strip())
    if not m:
        return None
    if m.group(4) is not None and float(m.group(4)) == 0:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def export_pptx(page, pptx_path):
    """把 Chrome 计算出的精确版式几何与文本导出为原生可编辑 PowerPoint (.pptx)."""
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.oxml.ns import qn
    from pptx.oxml import parse_xml

    data = page.evaluate(r"""() => {
      const cv = document.getElementById('canvas');
      const cr = cv.getBoundingClientRect();
      const rel = (e) => {
        const r = e.getBoundingClientRect();
        return {x: r.left - cr.left, y: r.top - cr.top, w: r.width, h: r.height};
      };
      const st = (e) => {
        const s = getComputedStyle(e);
        return {
          bg: s.backgroundColor, bc: s.borderTopColor, bw: parseFloat(s.borderTopWidth)||0,
          bs: s.borderTopStyle, fg: s.color, fs: parseFloat(s.fontSize)||11,
          fw: s.fontWeight, ff: s.fontFamily, ta: s.textAlign, rad: parseFloat(s.borderTopLeftRadius)||0
        };
      };
      const panels = Array.from(document.querySelectorAll('.spanel')).map(e => ({...rel(e), ...st(e)}));
      const groups = Array.from(document.querySelectorAll('.group')).map(e => ({...rel(e), ...st(e)}));
      const gtitles = Array.from(document.querySelectorAll('.gtitle')).map(e => ({...rel(e), ...st(e), text: e.innerText.trim()}));
      const slabels = Array.from(document.querySelectorAll('.slabel')).map(e => ({
        ...rel(e), ...st(e), text: e.innerText.trim(), vert: !e.classList.contains('h')
      }));
      const ssides = Array.from(document.querySelectorAll('.sside')).map(e => ({
        ...rel(e), ...st(e), text: e.innerText.trim(),
        lbc: getComputedStyle(e).borderLeftColor, lbw: parseFloat(getComputedStyle(e).borderLeftWidth)||0
      })).filter(x => x.text);
      const boxes = Array.from(document.querySelectorAll('.box')).map(e => {
        const head = e.querySelector('.bhead');
        const only = e.querySelector('.bonly');
        const items = Array.from(e.querySelectorAll('.bitems li')).map(li => li.innerText.trim());
        const inline = e.querySelector('.bitems.inline');
        const note = e.querySelector('.bnote');
        return {
          ...rel(e), ...st(e),
          head: head ? {...rel(head), ...st(head), text: head.innerText.trim()} : null,
          only: only ? {...rel(only), ...st(only), text: only.innerText.trim()} : null,
          items: items,
          inline: inline ? inline.innerText.trim() : null,
          note: note ? {...rel(note), ...st(note), text: note.innerText.trim()} : null,
          itemsBox: e.querySelector('.bitems') ? {...rel(e.querySelector('.bitems')), ...st(e.querySelector('.bitems'))} : null
        };
      });
      const titles = Array.from(document.querySelectorAll('.title')).map(e => ({...rel(e), ...st(e), text: e.innerText.trim()}));
      const paths = Array.from(document.querySelectorAll('#wires path')).map(p => ({
        d: p.getAttribute('d') || '',
        stroke: p.getAttribute('stroke') || '#333333',
        sw: parseFloat(p.getAttribute('stroke-width')) || 1.4,
        dash: !!p.getAttribute('stroke-dasharray'),
        arrow: !!p.getAttribute('marker-end')
      }));
      const elabels = Array.from(document.querySelectorAll('#wires text.elabel')).map(t => ({
        ...rel(t), ...st(t), text: t.textContent.trim(),
        vert: (t.getAttribute('style') || '').includes('vertical-rl')
      })).filter(x => x.text);
      return {W: cr.width, H: cr.height, panels, groups, gtitles, slabels, ssides, boxes, titles, paths, elabels};
    }""")

    prs = Presentation()
    px2in = lambda v: Inches(v / 96.0)
    px2pt = lambda v: Pt(v * 0.75)
    prs.slide_width = px2in(data["W"])
    prs.slide_height = px2in(data["H"])
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank

    def set_font(run, fs_px, fg_rgb, bold=False, is_head=False):
        run.font.size = px2pt(fs_px)
        run.font.bold = bold
        if fg_rgb:
            run.font.color.rgb = RGBColor(*fg_rgb)
        cjk = "黑体" if (bold or is_head) else "宋体"
        run.font.name = "Times New Roman"
        rPr = run._r.get_or_add_rPr()
        # 严格遵循 OOXML schema 顺序，确保 Microsoft Office 与 WPS 均无兼容警告
        for tag in ("a:ea", "a:cs"):
            for old in rPr.findall(qn(tag)):
                rPr.remove(old)
        rPr.append(parse_xml(f'<a:ea xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" typeface="{cjk}"/>'))
        rPr.append(parse_xml(f'<a:cs xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" typeface="Times New Roman"/>'))

    def set_dash(line, style):
        if style == "dashed":
            ln = line._get_or_add_ln()
            for old in ln.findall(qn("a:prstDash")):
                ln.remove(old)
            ln.append(parse_xml('<a:prstDash xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" val="dash"/>'))

    def add_rect(x, y, w, h, bg=None, bc=None, bw=0, bs="solid", rounded=True):
        st_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
        sh = slide.shapes.add_shape(st_type, px2in(x), px2in(y), px2in(w), px2in(h))
        sh.shadow.inherit = False
        if rounded and len(sh.adjustments) > 0:
            sh.adjustments[0] = min(0.08, 4.0 / max(min(w, h), 1.0))
        if bg:
            sh.fill.solid()
            sh.fill.fore_color.rgb = RGBColor(*bg)
        else:
            sh.fill.background()
        if bc and bw > 0:
            sh.line.color.rgb = RGBColor(*bc)
            sh.line.width = px2pt(bw)
            set_dash(sh.line, bs)
        else:
            sh.line.fill.background()
        return sh

    def style_tf(tf, margin_lr=0.04, margin_tb=0.02, anchor=MSO_ANCHOR.MIDDLE):
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = Inches(margin_lr)
        tf.margin_right = Inches(margin_lr)
        tf.margin_top = Inches(margin_tb)
        tf.margin_bottom = Inches(margin_tb)

    # 1. 背景底板 (.spanel) & 容器外框 (.group)
    for p in data["panels"]:
        bg, bc = _parse_rgb(p["bg"]), _parse_rgb(p["bc"])
        if bg or (bc and p["bw"] > 0):
            add_rect(p["x"], p["y"], p["w"], p["h"], bg, bc, p["bw"], p["bs"], rounded=True)
    for g in data["groups"]:
        add_rect(g["x"], g["y"], g["w"], g["h"], _parse_rgb(g["bg"]), _parse_rgb(g["bc"]), g["bw"], g["bs"], rounded=True)

    # 2. 左侧竖排阶段标签 (.slabel)
    for s in data["slabels"]:
        sh = add_rect(s["x"], s["y"], s["w"], s["h"], _parse_rgb(s["bg"]), _parse_rgb(s["bc"]), s["bw"], "solid", rounded=True)
        tf = sh.text_frame
        style_tf(tf, 0.01, 0.02, MSO_ANCHOR.MIDDLE)
        txt = "\n".join(list(s["text"].replace("\n", ""))) if s["vert"] else s["text"]
        lines = txt.split("\n")
        for idx, line in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            p.line_spacing = 1.05
            r = p.add_run()
            r.text = line
            set_font(r, s["fs"], _parse_rgb(s["fg"]), bold=True, is_head=True)

    # 3. 组标题胶囊 (.gtitle)
    for gt in data["gtitles"]:
        sh = add_rect(gt["x"], gt["y"], gt["w"], gt["h"], _parse_rgb(gt["bg"]), _parse_rgb(gt["bc"]), gt["bw"], "solid", rounded=True)
        tf = sh.text_frame
        style_tf(tf, 0.03, 0.01, MSO_ANCHOR.MIDDLE)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = gt["text"]
        set_font(r, gt["fs"], _parse_rgb(gt["fg"]), bold=True, is_head=True)

    # 4. 方框 (.box)
    for b in data["boxes"]:
        bg, bc = _parse_rgb(b["bg"]), _parse_rgb(b["bc"])
        # 带表头条的卡片统一采用直角矩形，保证表头与卡片在 Office/WPS 中严丝合缝
        sh = add_rect(b["x"], b["y"], b["w"], b["h"], bg, bc, b["bw"], b["bs"], rounded=(b["rad"] > 0 and not b["head"]))
        if b["head"]:
            # 表头条用独立矩形，方便单独改色或改字
            h = b["head"]
            hsh = add_rect(h["x"], h["y"], h["w"], h["h"], _parse_rgb(h["bg"]), bc, b["bw"], "solid", rounded=False)
            tf = hsh.text_frame
            style_tf(tf, 0.03, 0.01, MSO_ANCHOR.MIDDLE)
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = h["text"]
            set_font(r, h["fs"], _parse_rgb(h["fg"]), bold=True, is_head=True)
            # 条目内容区
            if b["itemsBox"] and (b["items"] or b["inline"]):
                ib = b["itemsBox"]
                tb = slide.shapes.add_textbox(px2in(ib["x"] - 2), px2in(ib["y"] - 2), px2in(ib["w"] + 4), px2in(ib["h"] + 4))
                tf = tb.text_frame
                style_tf(tf, 0.02, 0.01, MSO_ANCHOR.MIDDLE)
                lines = b["items"] if b["items"] else [b["inline"]]
                for idx, line in enumerate(lines):
                    p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
                    p.alignment = PP_ALIGN.LEFT
                    p.space_after = Pt(2) if idx < len(lines) - 1 else Pt(0)
                    p.line_spacing = 1.2
                    r = p.add_run()
                    r.text = line
                    set_font(r, ib["fs"], _parse_rgb(ib["fg"]), bold=False, is_head=False)
        elif b["only"]:
            tf = sh.text_frame
            style_tf(tf, 0.05, 0.02, MSO_ANCHOR.MIDDLE)
            o = b["only"]
            is_bold = str(o["fw"]) in ("700", "bold") or (str(o["fw"]).isdigit() and int(o["fw"]) >= 600)
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if b["ta"] == "center" else PP_ALIGN.LEFT
            p.line_spacing = 1.2
            r = p.add_run()
            r.text = o["text"]
            set_font(r, o["fs"], _parse_rgb(o["fg"]), bold=is_bold, is_head=is_bold)
            if b["note"]:
                n = b["note"]
                p2 = tf.add_paragraph()
                p2.alignment = PP_ALIGN.CENTER
                p2.space_before = Pt(2)
                r2 = p2.add_run()
                r2.text = n["text"]
                set_font(r2, n["fs"], _parse_rgb(n["fg"]), bold=False, is_head=False)

    # 5. 右侧章节文字 (若有) & 顶标题
    for s in data["ssides"]:
        tb = slide.shapes.add_textbox(px2in(s["x"]), px2in(s["y"]), px2in(s["w"]), px2in(s["h"]))
        tf = tb.text_frame
        style_tf(tf, 0.02, 0.01, MSO_ANCHOR.MIDDLE)
        for idx, line in enumerate(s["text"].split("\n")):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = line
            set_font(r, s["fs"], _parse_rgb(s["fg"]), bold=False, is_head=True)
    for t in data["titles"]:
        tb = slide.shapes.add_textbox(px2in(t["x"]), px2in(t["y"]), px2in(t["w"]), px2in(t["h"]))
        tf = tb.text_frame
        style_tf(tf, 0.02, 0.01, MSO_ANCHOR.MIDDLE)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = t["text"]
        set_font(r, t["fs"], _parse_rgb(t["fg"]), bold=True, is_head=True)

    # 6. 正交连线与实心箭头 (#wires path)
    import re
    for wp in data["paths"]:
        pts = [(float(x), float(y)) for x, y in re.findall(r"[ML]\s*([-\d.]+)\s*,\s*([-\d.]+)", wp["d"])]
        if len(pts) < 2:
            continue
        rgb = _parse_rgb(wp["stroke"])
        if rgb is None and wp["stroke"].startswith("#") and len(wp["stroke"]) == 7:
            h = wp["stroke"][1:]
            rgb = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        rgb = rgb or (51, 80, 45)
        for k in range(len(pts) - 1):
            x1, y1 = pts[k]
            x2, y2 = pts[k + 1]
            if abs(x2 - x1) < 0.2 and abs(y2 - y1) < 0.2:
                continue
            conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px2in(x1), px2in(y1), px2in(x2), px2in(y2))
            conn.shadow.inherit = False
            conn.line.color.rgb = RGBColor(*rgb)
            conn.line.width = px2pt(wp["sw"])
            if wp["dash"]:
                set_dash(conn.line, "dashed")
            if wp["arrow"] and k == len(pts) - 2:
                ln = conn.line._get_or_add_ln()
                ln.append(parse_xml('<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" type="triangle" w="med" len="med"/>'))

    # 7. 连线标签 (.elabel)
    for el in data.get("elabels", []):
        pad = 3
        tb = slide.shapes.add_textbox(px2in(el["x"] - pad), px2in(el["y"] - pad), px2in(el["w"] + 2 * pad), px2in(el["h"] + 2 * pad))
        tb.fill.solid()
        tb.fill.fore_color.rgb = RGBColor(255, 255, 255)
        tf = tb.text_frame
        style_tf(tf, 0.01, 0.01, MSO_ANCHOR.MIDDLE)
        txt = "\n".join(list(el["text"])) if el["vert"] else el["text"]
        for idx, line in enumerate(txt.split("\n")):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            p.line_spacing = 1.0
            r = p.add_run()
            r.text = line
            set_font(r, el["fs"], _parse_rgb(el["fg"]) or (51, 51, 51), bold=False, is_head=False)

    prs.save(pptx_path)


def render(spec_path, out_dir, formats, scale, theme_override=None):
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    theme = load_theme(theme_override or spec.get("theme", "default"))
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, spec.get("name", os.path.splitext(os.path.basename(spec_path))[0]))
    if theme_override:
        base += "_" + theme_override.split(":")[-1]
    doc = build_html(spec, theme)
    html_path = base + ".html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(doc)
    outs = [html_path] if "html" in formats else []

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = None
        for kw in ({"channel": "chrome"}, {"channel": "msedge"}, {}):
            try:
                browser = p.chromium.launch(**kw)
                break
            except Exception:
                continue
        if browser is None:
            raise SystemExit("无法启动 Chromium/Chrome/Edge")
        page = browser.new_page(device_scale_factor=scale, viewport={"width": 1400, "height": 1000})
        page.goto(Path(html_path).resolve().as_uri())
        page.wait_for_selector("body[data-ready='1']")
        page.evaluate("document.fonts.ready")
        box = page.eval_on_selector("#canvas", "e=>{const r=e.getBoundingClientRect();return [r.width,r.height]}")
        if "png" in formats:
            png = base + ".png"
            page.locator("#canvas").screenshot(path=png, omit_background=False)
            outs.append(png)
        if "pdf" in formats:
            pdf = base + ".pdf"
            page.pdf(path=pdf, width=f"{box[0] + 1}px", height=f"{box[1] + 2}px", print_background=True,
                     margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            outs.append(pdf)
        if "pptx" in formats:
            pptx = base + ".pptx"
            export_pptx(page, pptx)
            outs.append(pptx)
        browser.close()
    if "html" not in formats:
        os.remove(html_path)
    dpi = round(96 * scale)
    print(f"[ok] 画布 {box[0]:.0f}x{box[1]:.0f} CSS px  (宽 {spec.get('width_mm', 160)} mm, 高约 {box[1] * 25.4 / 96:.0f} mm), PNG≈{dpi} dpi")
    for o in outs:
        print("  ->", o)
    return outs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--formats", default="png,pdf,html,pptx")
    ap.add_argument("--scale", type=float, default=5.0, help="设备像素比; 5 ≈ 480 dpi")
    ap.add_argument("--theme", default=None, help="覆盖主题, 如 mono 或 agronomy:agri_green")
    a = ap.parse_args()
    render(a.spec, a.out or os.path.dirname(os.path.abspath(a.spec)), a.formats.split(","), a.scale, a.theme)
