"""
Academic Figure & Table Studio v2.0 — Classic Visio / TikZ Vector Diagram & Taxonomy Engine
(engines/tikz_visio_diagrams.py)

Generates authentic 2015–2022 peer-reviewed engineering diagrams & academic taxonomy trees:
  1. render_classic_bracket_tree()  — 《自动化学报》2019 (刘乃军等) 图 1 style borderless
                                      SimSun + Times New Roman orthogonal bracket taxonomy tree
  2. render_classic_rect_tree()     — IEEE TPAMI 2021 (De Lange et al.) Fig. 1 style compact
                                      sharp right-angle (rx=0) rectangular taxonomy tree
  3. render_classic_block_diagram() — 《自动化学报》2019 图 2 / IEEE T-RO 2021 Fig. 2 style
                                      sharp right-angle Visio/TikZ engineering block diagram
                                      with dashed subsystems, gray/45°-hatch semantic modules,
                                      90° orthogonal elbow connectors, slim sharp arrows, and
                                      italic math variables ($s_t$, $a_t$, $\\pi_0$, $\\Delta$).

Outputs simultaneously:
  - Pure W3C vector .svg (millimeter exact scale)
  - True vector .pdf (via Headless Chrome --headless=new --disable-gpu --print-to-pdf, ~1s)
  - High-resolution 600 DPI .png (via PyMuPDF rasterization of the vector PDF)
  - Native editable PowerPoint/WPS .pptx (via python-pptx, every shape/line/text natively editable)
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

import pymupdf as fitz  # PyMuPDF
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

GREEK_MAP = {
    r"\pi": "π",
    r"\Delta": "Δ",
    r"\delta": "δ",
    r"\theta": "θ",
    r"\phi": "φ",
    r"\sigma": "σ",
    r"\Sigma": "Σ",
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\eta": "η",
    r"\tau": "τ",
    r"\rho": "ρ",
    r"\omega": "ω",
    r"\circ": "°",
    r"\ ": " ",
    r"\to": "→",
    r"\rightarrow": "→",
    r"\times": "×",
    r"\pm": "±",
    r"\le": "≤",
    r"\ge": "≥",
    r"\neq": "≠",
}


def _find_chrome() -> str:
    for cand in CHROME_CANDIDATES:
        if Path(cand).exists():
            return cand
    found = shutil.which("chrome") or shutil.which("msedge") or shutil.which("google-chrome")
    if found:
        return found
    raise FileNotFoundError("Chrome/Edge executable not found for headless vector PDF rendering.")


def _rgb_tuple(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _replace_greek(s: str) -> str:
    for k, v in sorted(GREEK_MAP.items(), key=lambda kv: -len(kv[0])):
        s = s.replace(k, v)
    return s


def _svg_rich_spans(text: str, base_font_mm: float) -> str:
    """
    Convert lightweight math inline syntax like '$s_t$' or '$\\pi_0$' into crisp SVG <tspan>
    with Times New Roman italic variables and proper subscripts/superscripts.
    Plain text outside $...$ is HTML-escaped cleanly.
    """
    parts = re.split(r"(\$[^$]+\$)", str(text))
    out: List[str] = []
    sub_shift = round(base_font_mm * 0.28, 3)
    sup_shift = round(base_font_mm * 0.34, 3)
    sub_sz = round(base_font_mm * 0.72, 3)

    for part in parts:
        if not part:
            continue
        if part.startswith("$") and part.endswith("$") and len(part) >= 2:
            inner = _replace_greek(part[1:-1])
            # Tokenize subscript/superscript patterns like x_{ab}, x_t, x^2, plain
            tokens = re.findall(r"([A-Za-zπΔδθφσΣαβγλμητω0-9]+|[_^]\{[^}]+\}|[_^][A-Za-z0-9πθ]+|.)", inner)
            for tok in tokens:
                if tok.startswith("_"):
                    sub = tok[2:-1] if tok.startswith("_{") else tok[1:]
                    sub_esc = html.escape(sub)
                    is_it = bool(re.fullmatch(r"[A-Za-z]+", sub))
                    st = ' font-style="italic"' if is_it else ""
                    out.append(
                        f'<tspan font-family="Times New Roman" font-size="{sub_sz:.3f}" '
                        f'dy="{sub_shift:.3f}"{st}>{sub_esc}</tspan>'
                        f'<tspan dy="{-sub_shift:.3f}" font-size="0.01">&#8203;</tspan>'
                    )
                elif tok.startswith("^"):
                    sup = tok[2:-1] if tok.startswith("^{") else tok[1:]
                    sup_esc = html.escape(sup)
                    is_it = bool(re.fullmatch(r"[A-Za-z]+", sup))
                    st = ' font-style="italic"' if is_it else ""
                    out.append(
                        f'<tspan font-family="Times New Roman" font-size="{sub_sz:.3f}" '
                        f'dy="{-sup_shift:.3f}"{st}>{sup_esc}</tspan>'
                        f'<tspan dy="{sup_shift:.3f}" font-size="0.01">&#8203;</tspan>'
                    )
                else:
                    esc = html.escape(tok)
                    # Italicize ASCII Latin variables; keep Greek/digits/operators upright or classic
                    if re.fullmatch(r"[A-Za-z]+", tok):
                        out.append(f'<tspan font-family="Times New Roman" font-style="italic">{esc}</tspan>')
                    elif re.fullmatch(r"[πθφσαβγλμητω]", tok):
                        out.append(f'<tspan font-family="Times New Roman" font-style="italic">{esc}</tspan>')
                    else:
                        esc_op = esc.replace("-", "−")
                        out.append(f'<tspan font-family="Times New Roman">{esc_op}</tspan>')
        else:
            out.append(html.escape(part))
    return "".join(out)


def _strip_math_for_pptx(text: str) -> str:
    """Produce clean readable Unicode text for native PowerPoint shapes."""
    sub_map = str.maketrans("0123456789+-=()aeoxhklmnpst", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜ")
    sup_map = str.maketrans("0123456789+-=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾")

    def repl_math(m: re.Match) -> str:
        s = _replace_greek(m.group(1))
        s = re.sub(r"_\{([^}]+)\}", lambda k: k.group(1).translate(sub_map), s)
        s = re.sub(r"_([A-Za-z0-9])", lambda k: k.group(1).translate(sub_map), s)
        s = re.sub(r"\^\{([^}]+)\}", lambda k: k.group(1).translate(sup_map), s)
        s = re.sub(r"\^([0-9+-])", lambda k: k.group(1).translate(sup_map), s)
        return s

    return re.sub(r"\$([^$]+)\$", repl_math, str(text))


def _svg_defs(color_accent: str = "#003399", color_alert: str = "#C00000") -> str:
    return f"""  <defs>
    <!-- Classic TikZ slim sharp stealth arrowheads -->
    <marker id="arr-black" viewBox="0 0 10 6" refX="9.2" refY="3" markerWidth="2.3" markerHeight="1.55" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
      <path d="M 0,0.4 L 9.8,3 L 0,5.6 L 2.2,3 Z" fill="#000000"/>
    </marker>
    <marker id="arr-accent" viewBox="0 0 10 6" refX="9.2" refY="3" markerWidth="2.3" markerHeight="1.55" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
      <path d="M 0,0.4 L 9.8,3 L 0,5.6 L 2.2,3 Z" fill="{color_accent}"/>
    </marker>
    <marker id="arr-alert" viewBox="0 0 10 6" refX="9.2" refY="3" markerWidth="2.3" markerHeight="1.55" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
      <path d="M 0,0.4 L 9.8,3 L 0,5.6 L 2.2,3 Z" fill="{color_alert}"/>
    </marker>
    <marker id="arr-open" viewBox="0 0 10 6" refX="9.0" refY="3" markerWidth="2.3" markerHeight="1.55" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
      <path d="M 0.5,0.6 L 9.2,3 L 0.5,5.4" fill="none" stroke="#000000" stroke-width="1.1"/>
    </marker>
    <!-- Anti-moire wide-pitch 45-degree diagonal hatching (safe when reduced for print) -->
    <pattern id="hatch-45" width="2.8" height="2.8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="2.8" height="2.8" fill="#FFFFFF"/>
      <line x1="0" y1="0" x2="0" y2="2.8" stroke="#666666" stroke-width="0.24"/>
    </pattern>
    <pattern id="hatch-135" width="2.8" height="2.8" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
      <rect width="2.8" height="2.8" fill="#FFFFFF"/>
      <line x1="0" y1="0" x2="0" y2="2.8" stroke="#666666" stroke-width="0.24"/>
    </pattern>
    <pattern id="hatch-dots" width="1.8" height="1.8" patternUnits="userSpaceOnUse">
      <rect width="1.8" height="1.8" fill="#FFFFFF"/>
      <circle cx="0.9" cy="0.9" r="0.22" fill="#777777"/>
    </pattern>
  </defs>"""


def _render_svg_to_pdf_png(
    svg_content: str,
    width_mm: float,
    height_mm: float,
    out_stem: Union[str, Path],
    dpi: int = 600,
) -> Dict[str, Path]:
    """
    Save .svg, compile to exact 1:1 millimeter vector .pdf via Headless Chrome,
    and rasterize to crisp 600 DPI .png via PyMuPDF. Zero Playwright timeout risk.
    """
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    svg_path = out_stem.with_suffix(".svg")
    pdf_path = out_stem.with_suffix(".pdf")
    png_path = out_stem.with_suffix(".png")

    svg_path.write_text(svg_content, encoding="utf-8")

    html_wrapper = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  @page {{ size: {width_mm:.3f}mm {height_mm:.3f}mm; margin: 0; }}
  html, body {{
    margin: 0; padding: 0;
    width: {width_mm:.3f}mm; height: {height_mm:.3f}mm;
    background: #FFFFFF; overflow: hidden;
  }}
  svg {{ display: block; width: {width_mm:.3f}mm; height: {height_mm:.3f}mm; }}
</style>
</head>
<body>
{svg_content}
</body>
</html>"""

    chrome_exe = _find_chrome()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / "diagram.html"
        tmp_html.write_text(html_wrapper, encoding="utf-8")
        cmd = [
            chrome_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path.resolve()}",
            tmp_html.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Chrome vector PDF export failed ({res.returncode}): {res.stderr}")

    doc = fitz.open(str(pdf_path))
    page = doc[0]
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    pix.save(str(png_path))
    doc.close()

    return {"svg": svg_path, "pdf": pdf_path, "png": png_path}


def _pptx_add_arrow_end(connector, tail: bool = True, head: bool = False) -> None:
    """Attach a crisp slim triangle arrowhead to a python-pptx connector via DrawingML."""
    ln = connector.line._get_or_add_ln()
    if tail:
        el = OxmlElement("a:tailEnd")
        el.set("type", "triangle")
        el.set("w", "sm")
        el.set("len", "med")
        ln.append(el)
    if head:
        el = OxmlElement("a:headEnd")
        el.set("type", "triangle")
        el.set("w", "sm")
        el.set("len", "med")
        ln.append(el)


def _pptx_set_run_font(run, font_pt: float, lang: str = "zh", bold: bool = False, color: str = "#000000") -> None:
    run.font.size = Pt(font_pt)
    run.font.bold = bold
    r, g, b = _rgb_tuple(color)
    run.font.color.rgb = RGBColor(r, g, b)
    run.font.name = "Times New Roman"
    if lang == "zh":
        rPr = run._r.get_or_add_rPr()
        for tag, face in (("a:ea", "SimSun"), ("a:latin", "Times New Roman")):
            el = rPr.find(f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag.split(':')[1]}")
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
            el.set("typeface", face)


def _pptx_add_line(slide, x1: float, y1: float, x2: float, y2: float, lw_pt: float = 0.65,
                   color: str = "#000000", dashed: bool = False, arrow_end: bool = False, arrow_start: bool = False):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Mm(x1), Mm(y1), Mm(x2), Mm(y2))
    r, g, b = _rgb_tuple(color)
    conn.line.color.rgb = RGBColor(r, g, b)
    conn.line.width = Pt(lw_pt)
    if dashed:
        conn.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow_end or arrow_start:
        _pptx_add_arrow_end(conn, tail=arrow_end, head=arrow_start)
    return conn


def _pptx_add_textbox(slide, x: float, y: float, w: float, h: float, lines: Sequence[str],
                      font_pt: float = 8.0, lang: str = "zh", align: str = "center",
                      bold: bool = False, color: str = "#000000"):
    tb = slide.shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Mm(0.4)
    tf.margin_right = Mm(0.4)
    tf.margin_top = Mm(0.2)
    tf.margin_bottom = Mm(0.2)
    al_map = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = al_map.get(align, PP_ALIGN.CENTER)
        run = p.add_run()
        run.text = _strip_math_for_pptx(line)
        _pptx_set_run_font(run, font_pt=font_pt, lang=lang, bold=bold, color=color)
    return tb


# ===========================================================================
# 1. 《自动化学报》2019 图 1 同款：纯白无框宋体直角括号分类树
# ===========================================================================
def render_classic_bracket_tree(
    root_label: Union[str, Sequence[str]],
    branches: Sequence[Dict],
    out_stem: Union[str, Path],
    width_mm: float = 145.0,
    lang: str = "zh",
    font_pt: float = 8.0,
    row_pitch_mm: float = 6.2,
    group_gap_mm: float = 3.2,
    col_x_mm: Optional[Tuple[float, float, float, float]] = None,
    line_width_mm: float = 0.21,
    export_pptx: bool = True,
    dpi: int = 600,
) -> Dict[str, Path]:
    """
    Render an authentic 《自动化学报》2019 (刘乃军等) Fig. 1 borderless orthogonal bracket taxonomy tree.

    Args:
        root_label: Root label (string or list of lines, e.g. ["操作技能", "自进化方法"])
        branches: List of Level-1 branch dicts:
            {
                "label": str or list[str],      # Level-1 category (e.g. "动作策略更新")
                "children": [
                    {
                        "label": str,           # Level-2 subcategory (e.g. "残差动作修正")
                        "detail": str (opt),    # Optional right-side methods / citations (e.g. "ResiP, ReSkill [8–10]")
                    },
                    ...
                ]
            }
        col_x_mm: (x_root_right, x_l1_left, x_l2_left, x_detail_left) in mm.
                  Automatically calculated proportionally if None.
    """
    root_lines = [root_label] if isinstance(root_label, str) else list(root_label)
    has_detail = any(
        bool(ch.get("detail")) for br in branches for ch in br.get("children", [])
    )

    font_mm = font_pt * 0.352778
    pad_top = 4.0
    pad_bot = 4.0

    # Vertical layout: compute exact y-center for every leaf, L1 node, and root
    leaf_layouts: List[Dict] = []
    l1_layouts: List[Dict] = []
    cur_y = pad_top
    for b_idx, br in enumerate(branches):
        if b_idx > 0:
            cur_y += group_gap_mm
        children = br.get("children", [])
        b_y_list: List[float] = []
        for ch in children:
            cy = cur_y + row_pitch_mm / 2.0
            leaf_layouts.append({
                "branch_idx": b_idx,
                "label": ch["label"],
                "detail": ch.get("detail", ""),
                "y": cy,
            })
            b_y_list.append(cy)
            cur_y += row_pitch_mm
        l1_y = (min(b_y_list) + max(b_y_list)) / 2.0 if b_y_list else cur_y
        l1_labels = [br["label"]] if isinstance(br["label"], str) else list(br["label"])
        l1_layouts.append({
            "labels": l1_labels,
            "y": l1_y,
            "y_min": min(b_y_list) if b_y_list else l1_y,
            "y_max": max(b_y_list) if b_y_list else l1_y,
            "leaf_ys": b_y_list,
        })

    height_mm = round(cur_y + pad_bot, 2)
    root_y = (l1_layouts[0]["y"] + l1_layouts[-1]["y"]) / 2.0

    # Horizontal column coordinates (pure millimeter precision)
    if col_x_mm is None:
        if has_detail:
            x_root_r = round(width_mm * 0.175, 2)
            x_l1_l = round(width_mm * 0.225, 2)
            x_l1_r = round(width_mm * 0.425, 2)
            x_l2_l = round(width_mm * 0.475, 2)
            x_det_l = round(width_mm * 0.725, 2)
        else:
            x_root_r = round(width_mm * 0.22, 2)
            x_l1_l = round(width_mm * 0.29, 2)
            x_l1_r = round(width_mm * 0.56, 2)
            x_l2_l = round(width_mm * 0.63, 2)
            x_det_l = width_mm - 3.0
    else:
        x_root_r, x_l1_l, x_l2_l, x_det_l = col_x_mm
        x_l1_r = x_l2_l - 6.5

    x_b1 = (x_root_r + x_l1_l) / 2.0  # Vertical trunk between Root and L1
    x_b2 = (x_l1_r + x_l2_l) / 2.0    # Vertical trunk between L1 and L2

    font_stack = "'Times New Roman', 'SimSun', serif" if lang == "zh" else "'Times New Roman', serif"
    svg_parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm:.2f}mm" height="{height_mm:.2f}mm" '
        f'viewBox="0 0 {width_mm:.2f} {height_mm:.2f}">',
        f'  <rect x="0" y="0" width="{width_mm:.2f}" height="{height_mm:.2f}" fill="#FFFFFF"/>',
        f'  <g font-family="{font_stack}" font-size="{font_mm:.3f}" fill="#000000">',
    ]

    # Collect lines for both SVG and PPTX
    lines_geom: List[Tuple[float, float, float, float, bool]] = []  # (x1,y1,x2,y2,dashed)

    # Root → L1 bracket
    lines_geom.append((x_root_r + 1.2, root_y, x_b1, root_y, False))
    lines_geom.append((x_b1, l1_layouts[0]["y"], x_b1, l1_layouts[-1]["y"], False))
    for l1 in l1_layouts:
        lines_geom.append((x_b1, l1["y"], x_l1_l - 1.2, l1["y"], False))
        # L1 → L2 bracket
        lines_geom.append((x_l1_r + 1.2, l1["y"], x_b2, l1["y"], False))
        if len(l1["leaf_ys"]) > 1:
            lines_geom.append((x_b2, l1["y_min"], x_b2, l1["y_max"], False))
        for ly in l1["leaf_ys"]:
            lines_geom.append((x_b2, ly, x_l2_l - 1.2, ly, False))

    # Draw lines in SVG
    for x1, y1, x2, y2, is_dashed in lines_geom:
        dash = ' stroke-dasharray="1.2,0.9"' if is_dashed else ""
        svg_parts.append(
            f'    <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#000000" stroke-width="{line_width_mm:.3f}" stroke-linecap="square"{dash}/>'
        )

    # Subtle dotted leader from L2 label to detail column if detail present
    if has_detail:
        x_det_tick_l = x_det_l - 3.6
        x_det_tick_r = x_det_l - 1.0
        for lf in leaf_layouts:
            if lf["detail"]:
                svg_parts.append(
                    f'    <line x1="{x_det_tick_l:.2f}" y1="{lf["y"]:.2f}" '
                    f'x2="{x_det_tick_r:.2f}" y2="{lf["y"]:.2f}" '
                    f'stroke="#777777" stroke-width="0.16" stroke-dasharray="0.6,0.6"/>'
                )
                lines_geom.append((x_det_tick_l, lf["y"], x_det_tick_r, lf["y"], True))

    def emit_svg_multiline(x: float, cy: float, text_lines: Sequence[str], anchor: str, bold: bool = False):
        lh = font_mm * 1.32
        start_y = cy - (len(text_lines) - 1) * lh / 2.0 + font_mm * 0.34
        fw = ' font-weight="bold"' if bold else ""
        for i, ln in enumerate(text_lines):
            yy = start_y + i * lh
            svg_parts.append(
                f'    <text x="{x:.2f}" y="{yy:.2f}" text-anchor="{anchor}"{fw}>'
                f'{_svg_rich_spans(ln, font_mm)}</text>'
            )

    # Root text (right-aligned next to trunk — authentic 《自动化学报》2019 Fig. 1!)
    emit_svg_multiline(x_root_r, root_y, root_lines, anchor="end", bold=False)

    # L1 labels (centered cleanly between x_l1_l and x_l1_r)
    l1_cx = (x_l1_l + x_l1_r) / 2.0
    for l1 in l1_layouts:
        emit_svg_multiline(l1_cx, l1["y"], l1["labels"], anchor="middle", bold=False)

    # L2 labels & optional right-side methods/citations
    for lf in leaf_layouts:
        emit_svg_multiline(x_l2_l, lf["y"], [lf["label"]], anchor="start", bold=False)
        if has_detail and lf["detail"]:
            emit_svg_multiline(x_det_l, lf["y"], [lf["detail"]], anchor="start", bold=False)

    svg_parts.append("  </g>")
    svg_parts.append("</svg>")
    svg_str = "\n".join(svg_parts)

    outputs = _render_svg_to_pdf_png(svg_str, width_mm, height_mm, out_stem, dpi=dpi)

    # Native editable PowerPoint/WPS (.pptx)
    if export_pptx:
        prs = Presentation()
        prs.slide_width = Mm(width_mm)
        prs.slide_height = Mm(height_mm)
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        for x1, y1, x2, y2, is_dashed in lines_geom:
            _pptx_add_line(
                slide, x1, y1, x2, y2,
                lw_pt=line_width_mm / 0.352778,
                color="#777777" if is_dashed else "#000000",
                dashed=is_dashed,
            )
        _pptx_add_textbox(
            slide, 1.5, root_y - 6.0, x_root_r - 1.5, 12.0,
            root_lines, font_pt=font_pt, lang=lang, align="right",
        )
        for l1 in l1_layouts:
            _pptx_add_textbox(
                slide, x_l1_l - 0.5, l1["y"] - 5.5, (x_l1_r - x_l1_l) + 1.0, 11.0,
                l1["labels"], font_pt=font_pt, lang=lang, align="center",
            )
        for lf in leaf_layouts:
            l2_w = (x_det_l - x_l2_l - 3.0) if has_detail else (width_mm - x_l2_l - 2.0)
            _pptx_add_textbox(
                slide, x_l2_l - 0.4, lf["y"] - 2.8, l2_w, 5.6,
                [lf["label"]], font_pt=font_pt, lang=lang, align="left",
            )
            if has_detail and lf["detail"]:
                _pptx_add_textbox(
                    slide, x_det_l - 0.4, lf["y"] - 2.8, width_mm - x_det_l - 1.5, 5.6,
                    [lf["detail"]], font_pt=font_pt, lang=lang, align="left",
                )
        pptx_path = Path(out_stem).with_suffix(".pptx")
        prs.save(str(pptx_path))
        outputs["pptx"] = pptx_path

    return outputs


# ===========================================================================
# 4. v2.1 期刊门面级：层级视觉编码框图式分类树 (IEEE TPAMI + 自动化学报进阶版)
# ===========================================================================
def render_classic_hierarchical_taxonomy(
    root_label: Union[str, Sequence[str]],
    branches: Sequence[Dict],
    out_stem: Union[str, Path],
    width_mm: float = 145.0,
    lang: str = "zh",
    col_headers: Optional[Tuple[str, str, str, str]] = None,
    w_root_mm: float = 21.0,
    w_l1_mm: float = 26.5,
    w_l2_mm: float = 38.0,
    gap1_mm: float = 5.0,
    gap2_mm: float = 5.0,
    row_h_mm: float = 5.4,
    row_gap_mm: float = 1.1,
    group_gap_mm: float = 3.2,
    export_pptx: bool = True,
    dpi: int = 600,
) -> Dict[str, Path]:
    """
    Render a centerpiece publication-grade boxed hierarchical taxonomy tree (rx=0):
      - Clear 3-tier visual hierarchy:
          Root: double-border mid-gray (#D8D8D8), 8.4 pt bold, 0.30 mm outer stroke
          L1:   light-gray (#EAEAEA), 7.8 pt bold (+ optional concise subtitle in 6.6 pt), 0.25 mm stroke
          L2:   unified sharp split-rectangle with exact vertical divider aligning ALL rows:
                left cell = subcategory (7.5 pt SimSun, pure white #FFFFFF)
                right cell = representative methods & citations (7.3 pt Times, #F7F7F7 whisper gray)
      - Optional crisp column header rule across top for instant scannability
      - Zero jagged '---' dotted leaders, zero AI-slop rounded pills, 100% print-safe monochrome
      - Outputs .svg, vector .pdf, 600 DPI .png, and natively editable .pptx
    """
    root_lines = [root_label] if isinstance(root_label, str) else list(root_label)
    pad_x = 1.6
    pad_top = 7.2 if col_headers else 2.6
    pad_bot = 2.6

    x_root = pad_x
    x_l1 = x_root + w_root_mm + gap1_mm
    x_l2 = x_l1 + w_l1_mm + gap2_mm
    x_ref = x_l2 + w_l2_mm
    w_ref_mm = round(width_mm - pad_x - x_ref, 2)

    nodes: List[Dict] = []
    edges: List[Dict] = []
    l1_centers: List[float] = []

    # Optional crisp top column header row (classic booktabs-style underline)
    if col_headers:
        hdr_specs = [
            (x_root, w_root_mm, col_headers[0]),
            (x_l1, w_l1_mm, col_headers[1]),
            (x_l2, w_l2_mm, col_headers[2]),
            (x_ref, w_ref_mm, col_headers[3]),
        ]
        for hx, hw, htxt in hdr_specs:
            if htxt:
                nodes.append({
                    "x": hx, "y": 1.2, "w": hw, "h": 4.2,
                    "lines": [htxt], "style": "text",
                    "font_pt": 7.2, "bold": True, "align": "center", "text_color": "#222222",
                })
        edges.append({
            "points": [(pad_x, 5.6), (width_mm - pad_x, 5.6)],
            "arrow": "none", "lw": 0.20, "color": "#444444", "dashed": False,
        })

    cur_y = pad_top
    for b_idx, br in enumerate(branches):
        if b_idx > 0:
            cur_y += group_gap_mm
        children = br.get("children", [])
        c_ys: List[float] = []
        y_grp_top = cur_y

        for ch in children:
            y0 = cur_y
            cy = y0 + row_h_mm / 2.0
            # Left subcategory box (pure white)
            nodes.append({
                "x": x_l2, "y": y0, "w": w_l2_mm, "h": row_h_mm,
                "lines": [ch["label"]], "style": "white",
                "lw": 0.20, "font_pt": 7.5, "align": "left", "bold": False,
            })
            # Right aligned representative methods & citations cell (whisper gray #F7F7F7, seamlessly joined)
            nodes.append({
                "x": x_ref, "y": y0, "w": w_ref_mm, "h": row_h_mm,
                "lines": [ch.get("detail", "")], "style": "white",
                "fill": "#F7F7F7", "lw": 0.20, "font_pt": 7.3, "align": "left", "bold": False,
            })
            c_ys.append(cy)
            cur_y += row_h_mm + row_gap_mm

        cur_y -= row_gap_mm
        y_grp_bot = cur_y
        l1_cy = (y_grp_top + y_grp_bot) / 2.0
        l1_centers.append(l1_cy)

        # Level-1 box: spans neatly beside its group with clear gray visual hierarchy
        l1_lines = [br["label"]] if isinstance(br["label"], str) else list(br["label"])
        if br.get("subtitle"):
            l1_lines = l1_lines + [br["subtitle"]]
        l1_h = min(y_grp_bot - y_grp_top, max(11.5, len(l1_lines) * 4.0 + 3.6))
        nodes.append({
            "x": x_l1, "y": l1_cy - l1_h / 2.0, "w": w_l1_mm, "h": l1_h,
            "lines": l1_lines, "style": "gray",
            "lw": 0.26, "font_pt": 7.8, "align": "center", "bold": True,
        })

        # Crisp orthogonal trunk from L1 -> L2 rows
        mid2 = x_l1 + w_l1_mm + gap2_mm / 2.0
        edges.append({"points": [(x_l1 + w_l1_mm, l1_cy), (mid2, l1_cy)], "arrow": "none", "lw": 0.23})
        if len(c_ys) > 1:
            edges.append({"points": [(mid2, c_ys[0]), (mid2, c_ys[-1])], "arrow": "none", "lw": 0.23})
        for cy in c_ys:
            edges.append({"points": [(mid2, cy), (x_l2, cy)], "arrow": "none", "lw": 0.21})

    height_mm = round(cur_y + pad_bot, 2)
    root_cy = (l1_centers[0] + l1_centers[-1]) / 2.0
    root_h = max(14.5, len(root_lines) * 4.4 + 5.2)

    # Root node: bold double-border classic mid-gray centerpiece box
    nodes.insert(0, {
        "x": x_root, "y": root_cy - root_h / 2.0, "w": w_root_mm, "h": root_h,
        "lines": root_lines, "style": "double_gray",
        "lw": 0.30, "font_pt": 8.4, "align": "center", "bold": True,
    })

    mid1 = x_root + w_root_mm + gap1_mm / 2.0
    edges.append({"points": [(x_root + w_root_mm, root_cy), (mid1, root_cy)], "arrow": "none", "lw": 0.25})
    if len(l1_centers) > 1:
        edges.append({"points": [(mid1, l1_centers[0]), (mid1, l1_centers[-1])], "arrow": "none", "lw": 0.25})
    for cy in l1_centers:
        edges.append({"points": [(mid1, cy), (x_l1, cy)], "arrow": "none", "lw": 0.23})

    spec = {
        "width_mm": width_mm,
        "height_mm": height_mm,
        "lang": lang,
        "font_pt": 7.6,
        "groups": [],
        "nodes": nodes,
        "edges": edges,
        "brackets": [],
    }
    return render_classic_block_diagram(spec, out_stem=out_stem, export_pptx=export_pptx, dpi=dpi)


# ===========================================================================
# 2. IEEE TPAMI 2021 Fig. 1 同款：紧凑直角矩形分类树 (rx = 0)
# ===========================================================================
def render_classic_rect_tree(
    root_label: Union[str, Sequence[str]],
    branches: Sequence[Dict],
    out_stem: Union[str, Path],
    width_mm: float = 145.0,
    lang: str = "zh",
    color_mode: str = "mono",
    font_pt: float = 7.8,
    leaf_h_mm: float = 6.4,
    leaf_gap_mm: float = 1.6,
    group_gap_mm: float = 3.2,
    export_pptx: bool = True,
    dpi: int = 600,
) -> Dict[str, Path]:
    """
    Render an IEEE TPAMI 2021 Fig. 1 compact sharp right-angle (rx=0) taxonomy tree.
    Zero pills, zero shadows, 0.22 mm black strokes, monochrome gray or classic deep-navy accent.
    """
    root_lines = [root_label] if isinstance(root_label, str) else list(root_label)
    l1_fill = "#E8E8E8" if color_mode == "mono" else "#EBF0F7"
    l1_stroke = "#000000" if color_mode == "mono" else "#003399"
    root_fill = "#D9D9D9" if color_mode == "mono" else "#D9E2F3"

    font_mm = font_pt * 0.352778
    pad_x = 2.0
    pad_y = 3.0

    # Column widths
    w_root = round(width_mm * 0.16, 2)
    gap_1 = 5.5
    w_l1 = round(width_mm * 0.19, 2)
    gap_2 = 5.5
    w_l2 = round(width_mm - 2 * pad_x - w_root - gap_1 - w_l1 - gap_2, 2)

    x_root = pad_x
    x_l1 = x_root + w_root + gap_1
    x_l2 = x_l1 + w_l1 + gap_2

    cur_y = pad_y
    nodes: List[Dict] = []
    edges: List[Dict] = []
    l1_centers: List[float] = []

    for b_idx, br in enumerate(branches):
        if b_idx > 0:
            cur_y += group_gap_mm
        children = br.get("children", [])
        c_ys: List[float] = []
        for ch in children:
            y0 = cur_y
            cy = y0 + leaf_h_mm / 2.0
            lbl = ch["label"] + (f"（{ch['detail']}）" if (ch.get("detail") and lang == "zh") else (f" ({ch['detail']})" if ch.get("detail") else ""))
            nodes.append({
                "x": x_l2, "y": y0, "w": w_l2, "h": leaf_h_mm,
                "lines": [lbl], "fill": "#FFFFFF", "stroke": "#000000",
                "lw": 0.20, "align": "left", "bold": False,
            })
            c_ys.append(cy)
            cur_y += leaf_h_mm + leaf_gap_mm
        cur_y -= leaf_gap_mm
        y_top_grp = c_ys[0] - leaf_h_mm / 2.0
        y_bot_grp = c_ys[-1] + leaf_h_mm / 2.0
        l1_cy = (c_ys[0] + c_ys[-1]) / 2.0
        l1_lines = [br["label"]] if isinstance(br["label"], str) else list(br["label"])
        l1_h = max(leaf_h_mm + 2.0, min(y_bot_grp - y_top_grp, len(l1_lines) * font_mm * 1.6 + 3.2))
        nodes.append({
            "x": x_l1, "y": l1_cy - l1_h / 2.0, "w": w_l1, "h": l1_h,
            "lines": l1_lines, "fill": l1_fill, "stroke": l1_stroke,
            "lw": 0.23, "align": "center", "bold": False,
        })
        l1_centers.append(l1_cy)

        # Orthogonal trunk L1 -> L2
        mid2 = x_l1 + w_l1 + gap_2 / 2.0
        edges.append({"points": [(x_l1 + w_l1, l1_cy), (mid2, l1_cy)], "arrow": "none"})
        if len(c_ys) > 1:
            edges.append({"points": [(mid2, c_ys[0]), (mid2, c_ys[-1])], "arrow": "none"})
        for cy in c_ys:
            edges.append({"points": [(mid2, cy), (x_l2, cy)], "arrow": "none"})

    height_mm = round(cur_y + pad_y, 2)
    root_cy = (l1_centers[0] + l1_centers[-1]) / 2.0
    root_h = max(10.0, len(root_lines) * font_mm * 1.6 + 4.0)
    nodes.insert(0, {
        "x": x_root, "y": root_cy - root_h / 2.0, "w": w_root, "h": root_h,
        "lines": root_lines, "fill": root_fill, "stroke": "#000000",
        "lw": 0.26, "align": "center", "bold": True,
    })

    mid1 = x_root + w_root + gap_1 / 2.0
    edges.append({"points": [(x_root + w_root, root_cy), (mid1, root_cy)], "arrow": "none"})
    if len(l1_centers) > 1:
        edges.append({"points": [(mid1, l1_centers[0]), (mid1, l1_centers[-1])], "arrow": "none"})
    for cy in l1_centers:
        edges.append({"points": [(mid1, cy), (x_l1, cy)], "arrow": "none"})

    spec = {
        "width_mm": width_mm,
        "height_mm": height_mm,
        "lang": lang,
        "font_pt": font_pt,
        "groups": [],
        "nodes": nodes,
        "edges": edges,
        "brackets": [],
    }
    return render_classic_block_diagram(spec, out_stem=out_stem, export_pptx=export_pptx, dpi=dpi)


# ===========================================================================
# 3. 《自动化学报》2019 图 2 / IEEE T-RO 2021 Fig. 2 同款：经典 Visio/TikZ 直角工程框图
# ===========================================================================
def render_classic_block_diagram(
    spec: Dict,
    out_stem: Union[str, Path],
    export_pptx: bool = True,
    dpi: int = 600,
) -> Dict[str, Path]:
    """
    Render a classic 2015–2022 Visio/TikZ sharp right-angle (rx=0) engineering block diagram.

    `spec` schema (all coordinates in exact journal millimeters):
      width_mm (float): Canvas width in mm (e.g. 145.0通栏 or 68.0单栏)
      height_mm (float): Canvas height in mm
      lang (str): 'zh' (SimSun + Times New Roman) or 'en' (Times New Roman)
      font_pt (float): Default font size in pt (7.5–8.5)
      color_accent (str): Classic deep navy '#003399'
      color_alert (str): Classic crimson '#C00000'
      groups: list of subsystem containers:
          {x, y, w, h, label, label_pos='top-left'|'top-center'|'bottom-left',
           dashed=True, fill='none', stroke='#000000', lw=0.22, font_pt=None}
      nodes: list of sharp boxes / circles / pure text:
          {x, y, w, h, lines (str or list[str]),
           style='white'|'gray'|'hatch'|'hatch135'|'dots'|'double'|'accent'|'alert'|'circle'|'text',
           fill (opt), stroke (opt), lw (opt), align='center'|'left'|'right',
           bold=False, font_pt (opt), text_color='#000000', rx=0}
      edges: list of orthogonal connectors:
          {points: [(x0,y0), (x1,y1), ...],
           dashed=False, arrow='end'|'start'|'both'|'none'|'open',
           color='#000000', lw=0.22,
           label (opt), label_pos (x,y), label_anchor='middle'|'start'|'end',
           label_bg=False, label_font_pt (opt)}
      brackets: list of engineering measurement/comparison brackets:
          {x1, y1, x2, y2, tick=2.0, side='bottom'|'top'|'right'|'left',
           label (opt), label_offset=2.6, dashed=False, color='#000000', lw=0.20, font_pt (opt)}
    """
    width_mm = float(spec["width_mm"])
    height_mm = float(spec["height_mm"])
    lang = spec.get("lang", "zh")
    base_font_pt = float(spec.get("font_pt", 8.0))
    c_accent = spec.get("color_accent", "#003399")
    c_alert = spec.get("color_alert", "#C00000")
    font_stack = "'Times New Roman', 'SimSun', serif" if lang == "zh" else "'Times New Roman', serif"

    svg_parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm:.2f}mm" height="{height_mm:.2f}mm" '
        f'viewBox="0 0 {width_mm:.2f} {height_mm:.2f}">',
        _svg_defs(c_accent, c_alert),
        f'  <rect x="0" y="0" width="{width_mm:.2f}" height="{height_mm:.2f}" fill="#FFFFFF"/>',
    ]

    # --- Layer 1: Dashed / Solid Subsystem Groups ---
    groups = spec.get("groups", [])
    for grp in groups:
        gx, gy, gw, gh = grp["x"], grp["y"], grp["w"], grp["h"]
        g_fill = grp.get("fill", "none")
        g_stroke = grp.get("stroke", "#000000")
        g_lw = float(grp.get("lw", 0.22))
        g_dash = ' stroke-dasharray="1.8,1.1"' if grp.get("dashed", True) else ""
        svg_parts.append(
            f'  <rect x="{gx:.2f}" y="{gy:.2f}" width="{gw:.2f}" height="{gh:.2f}" '
            f'rx="0" ry="0" fill="{g_fill}" stroke="{g_stroke}" stroke-width="{g_lw:.3f}"{g_dash}/>'
        )
        if grp.get("label"):
            gf_pt = float(grp.get("font_pt", base_font_pt - 0.3))
            gf_mm = gf_pt * 0.352778
            lpos = grp.get("label_pos", "top-left")
            if lpos == "top-center":
                tx, ty, anc = gx + gw / 2.0, gy + gf_mm + 1.4, "middle"
            elif lpos == "bottom-left":
                tx, ty, anc = gx + 1.8, gy + gh - 1.4, "start"
            elif lpos == "bottom-center":
                tx, ty, anc = gx + gw / 2.0, gy + gh - 1.4, "middle"
            elif lpos == "above-left":
                tx, ty, anc = gx + 0.5, gy - 1.3, "start"
            else:
                tx, ty, anc = gx + 1.8, gy + gf_mm + 1.3, "start"
            gfw = ' font-weight="bold"' if grp.get("bold") else ""
            svg_parts.append(
                f'  <text x="{tx:.2f}" y="{ty:.2f}" font-family="{font_stack}" '
                f'font-size="{gf_mm:.3f}" text-anchor="{anc}" fill="{grp.get("label_color", "#000000")}"{gfw}>'
                f'{_svg_rich_spans(grp["label"], gf_mm)}</text>'
            )

    # --- Layer 2: Nodes (Strict rx=0 rectangles, classic hatch/gray/double/circle/text) ---
    nodes = spec.get("nodes", [])
    for nd in nodes:
        style_name = nd.get("style", "white")
        nx, ny, nw, nh = nd["x"], nd["y"], nd["w"], nd["h"]
        rx = float(nd.get("rx", 0.0))  # Strict rx=0 classic Visio/TikZ right angle!
        nf_pt = float(nd.get("font_pt", base_font_pt))
        nf_mm = nf_pt * 0.352778
        raw_lines = nd.get("lines", [])
        t_lines = [raw_lines] if isinstance(raw_lines, str) else list(raw_lines)
        t_color = nd.get("text_color", "#000000")
        bold = bool(nd.get("bold", False))
        align = nd.get("align", "center")

        if style_name == "circle":
            cx, cy = nx + nw / 2.0, ny + nh / 2.0
            rad = min(nw, nh) / 2.0
            svg_parts.append(
                f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{rad:.2f}" '
                f'fill="{nd.get("fill", "#FFFFFF")}" stroke="{nd.get("stroke", "#000000")}" '
                f'stroke-width="{float(nd.get("lw", 0.24)):.3f}"/>'
            )
        elif style_name != "text":
            default_fill = {
                "white": "#FFFFFF",
                "lightgray": "#F4F4F4",
                "gray": "#E6E6E6",
                "midgray": "#CECECE",
                "darkgray": "#303030",
                "hatch": "url(#hatch-45)",
                "hatch135": "url(#hatch-135)",
                "dots": "url(#hatch-dots)",
                "double": "#FFFFFF",
                "double_gray": "#D8D8D8",
                "accent": "#FFFFFF",
                "alert": "#FFFFFF",
            }.get(style_name, "#FFFFFF")
            default_stroke = {
                "accent": c_accent,
                "alert": c_alert,
            }.get(style_name, "#000000")
            fill = nd.get("fill", default_fill)
            stroke = nd.get("stroke", default_stroke)
            lw = float(nd.get("lw", 0.25))
            dash_attr = ' stroke-dasharray="1.6,1.0"' if nd.get("dashed", False) else ""

            svg_parts.append(
                f'  <rect x="{nx:.2f}" y="{ny:.2f}" width="{nw:.2f}" height="{nh:.2f}" '
                f'rx="{rx:.2f}" ry="{rx:.2f}" fill="{fill}" stroke="{stroke}" '
                f'stroke-width="{lw:.3f}"{dash_attr}/>'
            )
            if style_name in ("double", "double_gray"):
                inset = 0.85
                svg_parts.append(
                    f'  <rect x="{nx + inset:.2f}" y="{ny + inset:.2f}" '
                    f'width="{nw - 2*inset:.2f}" height="{nh - 2*inset:.2f}" '
                    f'rx="0" ry="0" fill="none" stroke="{stroke}" stroke-width="0.18"/>'
                )
            # For hatched boxes, place a crisp compact white center label plate so hatch border stays visible
            if style_name in ("hatch", "hatch135", "dots") and t_lines and nd.get("label_plate", True):
                plate_pad_x = float(nd.get("plate_pad_x", 3.4))
                plate_h = min(nh - 2.6, len(t_lines) * nf_mm * 1.32 + 1.0)
                plate_y = ny + (nh - plate_h) / 2.0
                svg_parts.append(
                    f'  <rect x="{nx + plate_pad_x:.2f}" y="{plate_y:.2f}" '
                    f'width="{max(2.0, nw - 2*plate_pad_x):.2f}" height="{plate_h:.2f}" '
                    f'fill="#FFFFFF" stroke="none"/>'
                )

        # Render text lines centered vertically inside box
        if t_lines:
            lh = nf_mm * 1.32
            cy = ny + nh / 2.0
            start_y = cy - (len(t_lines) - 1) * lh / 2.0 + nf_mm * 0.34
            if align == "left":
                tx, anc = nx + 1.8, "start"
            elif align == "right":
                tx, anc = nx + nw - 1.8, "end"
            else:
                tx, anc = nx + nw / 2.0, "middle"
            fw = ' font-weight="bold"' if bold else ""
            for i, ln in enumerate(t_lines):
                yy = start_y + i * lh
                svg_parts.append(
                    f'  <text x="{tx:.2f}" y="{yy:.2f}" font-family="{font_stack}" '
                    f'font-size="{nf_mm:.3f}" text-anchor="{anc}" fill="{t_color}"{fw}>'
                    f'{_svg_rich_spans(ln, nf_mm)}</text>'
                )

    # --- Layer 3: Orthogonal 90° Connectors & Arrows ---
    edges = spec.get("edges", [])
    for ed in edges:
        pts = ed["points"]
        if len(pts) < 2:
            continue
        e_col = ed.get("color", "#000000")
        e_lw = float(ed.get("lw", 0.22))
        e_dash = ' stroke-dasharray="1.5,1.0"' if ed.get("dashed", False) else ""
        arrow = ed.get("arrow", "end")
        mk_id = "arr-black"
        if arrow == "open":
            mk_id = "arr-open"
        elif e_col.lower() == c_accent.lower():
            mk_id = "arr-accent"
        elif e_col.lower() == c_alert.lower():
            mk_id = "arr-alert"
        mk_attrs = ""
        if arrow in ("end", "open"):
            mk_attrs = f' marker-end="url(#{mk_id})"'
        elif arrow == "start":
            mk_attrs = f' marker-start="url(#{mk_id})"'
        elif arrow == "both":
            mk_attrs = f' marker-start="url(#{mk_id})" marker-end="url(#{mk_id})"'

        d_str = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        svg_parts.append(
            f'  <path d="{d_str}" fill="none" stroke="{e_col}" stroke-width="{e_lw:.3f}" '
            f'stroke-linejoin="miter"{e_dash}{mk_attrs}/>'
        )
        if ed.get("label"):
            ef_pt = float(ed.get("label_font_pt", base_font_pt - 0.6))
            ef_mm = ef_pt * 0.352778
            if "label_pos" in ed:
                lx, ly = ed["label_pos"]
            else:
                mid_i = len(pts) // 2 - 1
                lx = (pts[mid_i][0] + pts[mid_i + 1][0]) / 2.0
                ly = (pts[mid_i][1] + pts[mid_i + 1][1]) / 2.0 - 1.2
            lanc = ed.get("label_anchor", "middle")
            if ed.get("label_bg", False):
                est_w = max(5.0, len(_strip_math_for_pptx(ed["label"])) * ef_mm * 0.72 + 1.6)
                bx = lx - est_w / 2.0 if lanc == "middle" else (lx - 0.8 if lanc == "start" else lx - est_w + 0.8)
                svg_parts.append(
                    f'  <rect x="{bx:.2f}" y="{ly - ef_mm * 0.95:.2f}" width="{est_w:.2f}" '
                    f'height="{ef_mm * 1.32:.2f}" fill="#FFFFFF" stroke="none"/>'
                )
            svg_parts.append(
                f'  <text x="{lx:.2f}" y="{ly:.2f}" font-family="{font_stack}" '
                f'font-size="{ef_mm:.3f}" text-anchor="{lanc}" fill="{ed.get("label_color", e_col)}">'
                f'{_svg_rich_spans(ed["label"], ef_mm)}</text>'
            )

    # --- Layer 4: Engineering Measurement / Comparison Brackets ---
    brackets = spec.get("brackets", [])
    for brk in brackets:
        x1, y1, x2, y2 = brk["x1"], brk["y1"], brk["x2"], brk["y2"]
        side = brk.get("side", "bottom")
        tk = float(brk.get("tick", 2.0))
        b_col = brk.get("color", "#000000")
        b_lw = float(brk.get("lw", 0.20))
        b_dash = ' stroke-dasharray="1.3,0.9"' if brk.get("dashed", False) else ""
        if side == "bottom":
            ym = max(y1, y2) + tk
            path_pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            lx, ly, anc = (x1 + x2) / 2.0, ym + float(brk.get("label_offset", 3.1)), "middle"
        elif side == "top":
            ym = min(y1, y2) - tk
            path_pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            lx, ly, anc = (x1 + x2) / 2.0, ym - float(brk.get("label_offset", 1.2)), "middle"
        elif side == "right":
            xm = max(x1, x2) + tk
            path_pts = [(x1, y1), (xm, y1), (xm, y2), (x2, y2)]
            lx, ly, anc = xm + float(brk.get("label_offset", 1.5)), (y1 + y2) / 2.0 + 0.9, "start"
        else:
            xm = min(x1, x2) - tk
            path_pts = [(x1, y1), (xm, y1), (xm, y2), (x2, y2)]
            lx, ly, anc = xm - float(brk.get("label_offset", 1.5)), (y1 + y2) / 2.0 + 0.9, "end"

        d_str = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in path_pts)
        svg_parts.append(
            f'  <path d="{d_str}" fill="none" stroke="{b_col}" stroke-width="{b_lw:.3f}"{b_dash}/>'
        )
        if brk.get("label"):
            bf_pt = float(brk.get("font_pt", base_font_pt - 0.5))
            bf_mm = bf_pt * 0.352778
            svg_parts.append(
                f'  <text x="{lx:.2f}" y="{ly:.2f}" font-family="{font_stack}" '
                f'font-size="{bf_mm:.3f}" text-anchor="{anc}" fill="{b_col}">'
                f'{_svg_rich_spans(brk["label"], bf_mm)}</text>'
            )

    svg_parts.append("</svg>")
    svg_str = "\n".join(svg_parts)
    outputs = _render_svg_to_pdf_png(svg_str, width_mm, height_mm, out_stem, dpi=dpi)

    # --- Native Editable PowerPoint / WPS (.pptx) ---
    if export_pptx:
        prs = Presentation()
        prs.slide_width = Mm(width_mm)
        prs.slide_height = Mm(height_mm)
        slide = prs.slides.add_slide(prs.slide_layouts[6])

        for grp in groups:
            shp = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, Mm(grp["x"]), Mm(grp["y"]), Mm(grp["w"]), Mm(grp["h"])
            )
            if grp.get("fill", "none") == "none":
                shp.fill.background()
            else:
                shp.fill.solid()
                r, g, b = _rgb_tuple(grp["fill"])
                shp.fill.fore_color.rgb = RGBColor(r, g, b)
            r, g, b = _rgb_tuple(grp.get("stroke", "#000000"))
            shp.line.color.rgb = RGBColor(r, g, b)
            shp.line.width = Pt(float(grp.get("lw", 0.22)) / 0.352778)
            if grp.get("dashed", True):
                shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            if grp.get("label"):
                _pptx_add_textbox(
                    slide, grp["x"] + 1.0, grp["y"] + 0.5, grp["w"] - 2.0, 4.5,
                    [grp["label"]],
                    font_pt=float(grp.get("font_pt", base_font_pt - 0.3)),
                    lang=lang, align="left", bold=bool(grp.get("bold", False)),
                )

        for nd in nodes:
            style_name = nd.get("style", "white")
            raw_lines = nd.get("lines", [])
            t_lines = [raw_lines] if isinstance(raw_lines, str) else list(raw_lines)
            nf_pt = float(nd.get("font_pt", base_font_pt))
            if style_name == "text":
                _pptx_add_textbox(
                    slide, nd["x"], nd["y"], nd["w"], nd["h"], t_lines,
                    font_pt=nf_pt, lang=lang, align=nd.get("align", "center"),
                    bold=bool(nd.get("bold", False)), color=nd.get("text_color", "#000000"),
                )
            else:
                shape_type = MSO_SHAPE.OVAL if style_name == "circle" else MSO_SHAPE.RECTANGLE
                shp = slide.shapes.add_shape(shape_type, Mm(nd["x"]), Mm(nd["y"]), Mm(nd["w"]), Mm(nd["h"]))
                fill_hex = nd.get(
                    "fill",
                    {
                        "lightgray": "#F4F4F4",
                        "gray": "#E6E6E6",
                        "midgray": "#CECECE",
                        "darkgray": "#303030",
                        "double_gray": "#D8D8D8",
                        "hatch": "#ECECEC",
                        "hatch135": "#ECECEC",
                        "dots": "#F0F0F0",
                    }.get(style_name, "#FFFFFF"),
                )
                if fill_hex.startswith("url("):
                    fill_hex = "#F0F0F0"
                shp.fill.solid()
                r, g, b = _rgb_tuple(fill_hex)
                shp.fill.fore_color.rgb = RGBColor(r, g, b)
                stroke_hex = nd.get("stroke", c_accent if style_name == "accent" else (c_alert if style_name == "alert" else "#000000"))
                r, g, b = _rgb_tuple(stroke_hex)
                shp.line.color.rgb = RGBColor(r, g, b)
                shp.line.width = Pt(float(nd.get("lw", 0.25)) / 0.352778)
                if nd.get("dashed", False):
                    shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
                if t_lines:
                    tf = shp.text_frame
                    tf.word_wrap = False
                    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                    tf.margin_left = Mm(0.6)
                    tf.margin_right = Mm(0.6)
                    tf.margin_top = Mm(0.3)
                    tf.margin_bottom = Mm(0.3)
                    al_map = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
                    for i, ln in enumerate(t_lines):
                        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                        p.alignment = al_map.get(nd.get("align", "center"), PP_ALIGN.CENTER)
                        run = p.add_run()
                        run.text = _strip_math_for_pptx(ln)
                        _pptx_set_run_font(
                            run, font_pt=nf_pt, lang=lang,
                            bold=bool(nd.get("bold", False)),
                            color=nd.get("text_color", "#000000"),
                        )

        for ed in edges:
            pts = ed["points"]
            arrow = ed.get("arrow", "end")
            lw_pt = float(ed.get("lw", 0.22)) / 0.352778
            for seg_i in range(len(pts) - 1):
                x1, y1 = pts[seg_i]
                x2, y2 = pts[seg_i + 1]
                is_first = (seg_i == 0)
                is_last = (seg_i == len(pts) - 2)
                _pptx_add_line(
                    slide, x1, y1, x2, y2,
                    lw_pt=lw_pt,
                    color=ed.get("color", "#000000"),
                    dashed=bool(ed.get("dashed", False)),
                    arrow_end=is_last and arrow in ("end", "both", "open"),
                    arrow_start=is_first and arrow in ("start", "both"),
                )
            if ed.get("label") and "label_pos" in ed:
                lx, ly = ed["label_pos"]
                _pptx_add_textbox(
                    slide, lx - 12.0, ly - 3.2, 24.0, 4.2, [ed["label"]],
                    font_pt=float(ed.get("label_font_pt", base_font_pt - 0.6)),
                    lang=lang, align="center", color=ed.get("label_color", ed.get("color", "#000000")),
                )

        pptx_path = Path(out_stem).with_suffix(".pptx")
        prs.save(str(pptx_path))
        outputs["pptx"] = pptx_path

    return outputs


# ===========================================================================
# 4. v2.1 期刊门面级：层级视觉编码框图式分类树 (IEEE TPAMI + 自动化学报进阶版)
# ===========================================================================
def render_classic_hierarchical_taxonomy(
    root_label: Union[str, Sequence[str]],
    branches: Sequence[Dict],
    out_stem: Union[str, Path],
    width_mm: float = 145.0,
    lang: str = "zh",
    col_headers: Optional[Tuple[str, str, str, str]] = None,
    w_root_mm: float = 21.0,
    w_l1_mm: float = 26.5,
    w_l2_mm: float = 38.0,
    gap1_mm: float = 5.0,
    gap2_mm: float = 5.0,
    row_h_mm: float = 5.4,
    row_gap_mm: float = 1.1,
    group_gap_mm: float = 3.2,
    export_pptx: bool = True,
    dpi: int = 600,
) -> Dict[str, Path]:
    """
    Render a centerpiece publication-grade boxed hierarchical taxonomy tree (rx=0):
      - Clear 3-tier visual hierarchy:
          Root: double-border mid-gray (#D8D8D8), 8.4 pt bold, 0.30 mm outer stroke
          L1:   light-gray (#EAEAEA), 7.8 pt bold (+ optional concise subtitle in 6.6 pt), 0.25 mm stroke
          L2:   unified sharp split-rectangle with exact vertical divider aligning ALL rows:
                left cell = subcategory (7.5 pt SimSun, pure white #FFFFFF)
                right cell = representative methods & citations (7.3 pt Times, #F7F7F7 whisper gray)
      - Optional crisp column header rule across top for instant scannability
      - Zero jagged '---' dotted leaders, zero AI-slop rounded pills, 100% print-safe monochrome
      - Outputs .svg, vector .pdf, 600 DPI .png, and natively editable .pptx
    """
    root_lines = [root_label] if isinstance(root_label, str) else list(root_label)
    pad_x = 1.6
    pad_top = 7.2 if col_headers else 2.6
    pad_bot = 2.6

    x_root = pad_x
    x_l1 = x_root + w_root_mm + gap1_mm
    x_l2 = x_l1 + w_l1_mm + gap2_mm
    x_ref = x_l2 + w_l2_mm
    w_ref_mm = round(width_mm - pad_x - x_ref, 2)

    nodes: List[Dict] = []
    edges: List[Dict] = []
    l1_centers: List[float] = []

    # Optional crisp top column header row (classic booktabs-style underline)
    if col_headers:
        hdr_specs = [
            (x_root, w_root_mm, col_headers[0]),
            (x_l1, w_l1_mm, col_headers[1]),
            (x_l2, w_l2_mm, col_headers[2]),
            (x_ref, w_ref_mm, col_headers[3]),
        ]
        for hx, hw, htxt in hdr_specs:
            if htxt:
                nodes.append({
                    "x": hx, "y": 1.2, "w": hw, "h": 4.2,
                    "lines": [htxt], "style": "text",
                    "font_pt": 7.2, "bold": True, "align": "center", "text_color": "#222222",
                })
        edges.append({
            "points": [(pad_x, 5.6), (width_mm - pad_x, 5.6)],
            "arrow": "none", "lw": 0.20, "color": "#444444", "dashed": False,
        })

    cur_y = pad_top
    for b_idx, br in enumerate(branches):
        if b_idx > 0:
            cur_y += group_gap_mm
        children = br.get("children", [])
        c_ys: List[float] = []
        y_grp_top = cur_y

        for ch in children:
            y0 = cur_y
            cy = y0 + row_h_mm / 2.0
            # Left subcategory box (pure white)
            nodes.append({
                "x": x_l2, "y": y0, "w": w_l2_mm, "h": row_h_mm,
                "lines": [ch["label"]], "style": "white",
                "lw": 0.20, "font_pt": 7.5, "align": "left", "bold": False,
            })
            # Right aligned representative methods & citations cell (whisper gray #F7F7F7, seamlessly joined)
            nodes.append({
                "x": x_ref, "y": y0, "w": w_ref_mm, "h": row_h_mm,
                "lines": [ch.get("detail", "")], "style": "white",
                "fill": "#F7F7F7", "lw": 0.20, "font_pt": 7.3, "align": "left", "bold": False,
            })
            c_ys.append(cy)
            cur_y += row_h_mm + row_gap_mm

        cur_y -= row_gap_mm
        y_grp_bot = cur_y
        l1_cy = (y_grp_top + y_grp_bot) / 2.0
        l1_centers.append(l1_cy)

        # Level-1 box: spans neatly beside its group with clear gray visual hierarchy
        l1_lines = [br["label"]] if isinstance(br["label"], str) else list(br["label"])
        if br.get("subtitle"):
            l1_lines = l1_lines + [br["subtitle"]]
        l1_h = min(y_grp_bot - y_grp_top, max(11.5, len(l1_lines) * 4.0 + 3.6))
        nodes.append({
            "x": x_l1, "y": l1_cy - l1_h / 2.0, "w": w_l1_mm, "h": l1_h,
            "lines": l1_lines, "style": "gray",
            "lw": 0.26, "font_pt": 7.8, "align": "center", "bold": True,
        })

        # Crisp orthogonal trunk from L1 -> L2 rows
        mid2 = x_l1 + w_l1_mm + gap2_mm / 2.0
        edges.append({"points": [(x_l1 + w_l1_mm, l1_cy), (mid2, l1_cy)], "arrow": "none", "lw": 0.23})
        if len(c_ys) > 1:
            edges.append({"points": [(mid2, c_ys[0]), (mid2, c_ys[-1])], "arrow": "none", "lw": 0.23})
        for cy in c_ys:
            edges.append({"points": [(mid2, cy), (x_l2, cy)], "arrow": "none", "lw": 0.21})

    height_mm = round(cur_y + pad_bot, 2)
    root_cy = (l1_centers[0] + l1_centers[-1]) / 2.0
    root_h = max(14.5, len(root_lines) * 4.4 + 5.2)

    # Root node: bold double-border classic mid-gray centerpiece box
    nodes.insert(0, {
        "x": x_root, "y": root_cy - root_h / 2.0, "w": w_root_mm, "h": root_h,
        "lines": root_lines, "style": "double_gray",
        "lw": 0.30, "font_pt": 8.4, "align": "center", "bold": True,
    })

    mid1 = x_root + w_root_mm + gap1_mm / 2.0
    edges.append({"points": [(x_root + w_root_mm, root_cy), (mid1, root_cy)], "arrow": "none", "lw": 0.25})
    if len(l1_centers) > 1:
        edges.append({"points": [(mid1, l1_centers[0]), (mid1, l1_centers[-1])], "arrow": "none", "lw": 0.25})
    for cy in l1_centers:
        edges.append({"points": [(mid1, cy), (x_l1, cy)], "arrow": "none", "lw": 0.23})

    spec = {
        "width_mm": width_mm,
        "height_mm": height_mm,
        "lang": lang,
        "font_pt": 7.6,
        "groups": [],
        "nodes": nodes,
        "edges": edges,
        "brackets": [],
    }
    return render_classic_block_diagram(spec, out_stem=out_stem, export_pptx=export_pptx, dpi=dpi)
