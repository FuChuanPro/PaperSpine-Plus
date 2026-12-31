"""
Academic Figure & Table Studio v2.0 — Classic GB/T & LaTeX booktabs Three-Line Table Engine
(engines/three_line_table.py)

Generates publication-grade classic three-line tables simultaneously in:
  1. Editable Microsoft Word / WPS (.docx) — pure OOXML 1.5 pt / 0.75 pt / 1.5 pt borders,
     zero vertical lines, pure white classic print mode (header_shade=None by default),
     tblHeader repeat on page break, cantSplit anti-row-break, bilingual CN+EN caption support,
     inline **bold** (best), __underline__ (2nd best), and *italic* statistical symbols.
  2. LaTeX booktabs (.tex)
  3. Clean Markdown (.md)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


def _set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
    """Apply OOXML borders. sz is in eighths of a point (12 = 1.5pt, 6 = 0.75pt, 4 = 0.5pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for side, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        existing = tcBorders.find(qn(f"w:{side}"))
        if existing is not None:
            tcBorders.remove(existing)
        el = OxmlElement(f"w:{side}")
        if spec is None:
            el.set(qn("w:val"), "none")
        else:
            el.set(qn("w:val"), spec.get("val", "single"))
            el.set(qn("w:sz"), str(spec.get("sz", 6)))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), spec.get("color", "000000"))
        tcBorders.append(el)


def _set_cell_margins(cell, top=55, bottom=55, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn("w:tcMar"))
    if tcMar is not None:
        tcPr.remove(tcMar)
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_cell_shading(cell, hex_fill: Optional[str]):
    if not hex_fill:
        return
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_fill.lstrip("#")}"/>')
    tcPr.append(shd)


def _set_row_props(row, is_header: bool = False):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))
    if is_header and trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def _format_run(run, lang: str, size_pt: float, bold: bool = False, italic: bool = False, underline: bool = False):
    run.bold = bold
    run.italic = italic
    run.underline = underline
    run.font.size = Pt(size_pt)
    run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    run.font.name = "Times New Roman"
    if lang == "zh":
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.append(rFonts)
        rFonts.set(qn("w:eastAsia"), "SimSun")
        rFonts.set(qn("w:ascii"), "Times New Roman")
        rFonts.set(qn("w:hAnsi"), "Times New Roman")


def _add_rich_runs(paragraph, text: str, lang: str, size_pt: float, default_bold: bool = False):
    """Parse lightweight inline **bold**, __underline__, and *italic* tokens into Word runs."""
    pattern = r"(\*\*[^*]+\*\*|__[^_]+__|\*[^*]+\*)"
    parts = re.split(pattern, str(text))
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            _format_run(paragraph.add_run(part[2:-2]), lang=lang, size_pt=size_pt, bold=True)
        elif part.startswith("__") and part.endswith("__") and len(part) > 4:
            _format_run(paragraph.add_run(part[2:-2]), lang=lang, size_pt=size_pt, bold=default_bold, underline=True)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            _format_run(paragraph.add_run(part[1:-1]), lang=lang, size_pt=size_pt, bold=default_bold, italic=True)
        else:
            _format_run(paragraph.add_run(part), lang=lang, size_pt=size_pt, bold=default_bold)


def _tex_format(s: str) -> str:
    """Convert **bold**, __underline__, *italic* and escape LaTeX special characters."""
    def esc(raw: str) -> str:
        return (
            raw.replace("\\", r"\textbackslash{}")
            .replace("%", r"\%")
            .replace("&", r"\&")
            .replace("_", r"\_")
            .replace("#", r"\#")
            .replace("↑", r"$\uparrow$")
            .replace("↓", r"$\downarrow$")
            .replace("√", r"$\checkmark$")
            .replace("×", r"$\times$")
            .replace("○", r"$\circ$")
            .replace("±", r"$\pm$")
        )

    parts = re.split(r"(\*\*[^*]+\*\*|__[^_]+__|\*[^*]+\*)", str(s))
    out: List[str] = []
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append(r"\textbf{" + esc(part[2:-2]) + "}")
        elif part.startswith("__") and part.endswith("__") and len(part) > 4:
            out.append(r"\underline{" + esc(part[2:-2]) + "}")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append(r"\textit{" + esc(part[1:-1]) + "}")
        else:
            out.append(esc(part))
    return "".join(out)


def generate_three_line_table(
    title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    out_stem: Union[str, Path],
    lang: str = "zh",
    title_en: Optional[str] = None,
    footnote: Optional[str] = None,
    group_headers: Optional[Sequence[Tuple[str, int, int]]] = None,
    col_alignments: Optional[Sequence[str]] = None,
    col_widths_cm: Optional[Sequence[float]] = None,
    header_shade: Optional[str] = None,
    highlight_rows: Optional[Sequence[int]] = None,
    body_fontsize: float = 8.5,
) -> Dict[str, Path]:
    """
    Generate classic GB/T & LaTeX booktabs three-line table in .docx, .tex, and .md.

    Args:
        title: Primary table caption (e.g. '表 1  代表性操作技能自进化方法横向对比')
        headers: Bottom-level column headers
        rows: 2D list of cell strings (supports **bold**, __underline__, *italic*)
        out_stem: Output path stem without extension
        lang: 'zh' (SimSun + Times New Roman) or 'en' (Times New Roman)
        title_en: Optional English bilingual caption line (required by 《自动化学报》《机器人》《计算机学报》)
        footnote: Footnote beneath bottom rule explaining abbreviations/symbols
        group_headers: Optional [(label, start_col, end_col_inclusive), ...]
        col_alignments: Optional ['left' | 'center' | 'right', ...]
        col_widths_cm: Optional explicit column widths in cm
        header_shade: None by default (pure white classic journal print mode!)
        highlight_rows: Optional 0-based body row indices to separate with a subtle 0.5 pt top rule
        body_fontsize: Body font size in pt (default 8.5 pt for Chinese journals, 9.0 pt for thesis)
    """
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    ncols = len(headers)
    if col_alignments is None:
        col_alignments = ["left"] + ["center"] * (ncols - 1)
    hl_set = set(highlight_rows or [])

    # ---------------------------------------------------------
    # 1. Editable Word / WPS (.docx) Three-Line Table
    # ---------------------------------------------------------
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.54)
        sec.bottom_margin = Cm(2.54)
        sec.left_margin = Cm(2.54)
        sec.right_margin = Cm(2.54)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER if lang == "zh" else WD_ALIGN_PARAGRAPH.LEFT
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2 if title_en else 4)
    p_title.paragraph_format.keep_with_next = True
    _format_run(p_title.add_run(title), lang=lang, size_pt=body_fontsize + 1.0, bold=True)

    if title_en:
        p_en = doc.add_paragraph()
        p_en.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_en.paragraph_format.space_before = Pt(0)
        p_en.paragraph_format.space_after = Pt(4)
        p_en.paragraph_format.keep_with_next = True
        _format_run(p_en.add_run(title_en), lang="en", size_pt=body_fontsize + 0.5, bold=False)

    has_group = bool(group_headers)
    header_rows = 2 if has_group else 1
    total_rows = header_rows + len(rows)

    table = doc.add_table(rows=total_rows, cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = col_widths_cm is None

    tblPr = table._tbl.tblPr
    tblBorders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(tblBorders)

    THICK = {"val": "single", "sz": 12, "color": "000000"}     # 1.5 pt
    THIN = {"val": "single", "sz": 6, "color": "000000"}       # 0.75 pt
    SUB_THIN = {"val": "single", "sz": 4, "color": "000000"}   # 0.5 pt

    align_map = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }

    if has_group:
        _set_row_props(table.rows[0], is_header=True)
        covered = set()
        for label, c0, c1 in group_headers:
            cell = table.cell(0, c0)
            if c1 > c0:
                cell = cell.merge(table.cell(0, c1))
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top=50, bottom=35, left=75, right=75)
            _set_cell_shading(cell, header_shade)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            _add_rich_runs(p, label, lang=lang, size_pt=body_fontsize + 0.3, default_bold=True)
            _set_cell_borders(cell, top=THICK, bottom=SUB_THIN)
            for c in range(c0, c1 + 1):
                covered.add(c)
        for c in range(ncols):
            if c not in covered:
                cell = table.cell(0, c)
                _set_cell_borders(cell, top=THICK, bottom=None)
                _set_cell_margins(cell, top=50, bottom=35, left=75, right=75)
                _set_cell_shading(cell, header_shade)

    h_row_idx = 1 if has_group else 0
    _set_row_props(table.rows[h_row_idx], is_header=True)
    for c, htext in enumerate(headers):
        cell = table.cell(h_row_idx, c)
        if col_widths_cm and c < len(col_widths_cm):
            cell.width = Cm(col_widths_cm[c])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_margins(cell, top=48, bottom=52, left=75, right=75)
        _set_cell_shading(cell, header_shade)
        p = cell.paragraphs[0]
        p.alignment = align_map.get(col_alignments[c], WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        _add_rich_runs(p, str(htext), lang=lang, size_pt=body_fontsize + 0.3, default_bold=True)
        _set_cell_borders(cell, top=(None if has_group else THICK), bottom=THIN)

    for r_i, r_vals in enumerate(rows):
        is_last = (r_i == len(rows) - 1)
        row_obj = table.rows[header_rows + r_i]
        _set_row_props(row_obj, is_header=False)
        top_border = SUB_THIN if r_i in hl_set else None
        for c, val in enumerate(r_vals):
            cell = table.cell(header_rows + r_i, c)
            if col_widths_cm and c < len(col_widths_cm):
                cell.width = Cm(col_widths_cm[c])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top=38, bottom=38, left=75, right=75)
            p = cell.paragraphs[0]
            p.alignment = align_map.get(col_alignments[c], WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            _add_rich_runs(p, str(val), lang=lang, size_pt=body_fontsize, default_bold=False)
            _set_cell_borders(cell, top=top_border, bottom=(THICK if is_last else None))

    if footnote:
        p_note = doc.add_paragraph()
        p_note.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_note.paragraph_format.space_before = Pt(3)
        p_note.paragraph_format.space_after = Pt(4)
        _add_rich_runs(p_note, footnote, lang=lang, size_pt=body_fontsize - 0.5, default_bold=False)

    docx_path = out_stem.with_suffix(".docx")
    doc.save(str(docx_path))

    # ---------------------------------------------------------
    # 2. LaTeX booktabs (.tex)
    # ---------------------------------------------------------
    col_spec = "".join(a[0] for a in col_alignments)
    tex_lines = [
        r"\begin{table}[htbp]",
        r"  \centering",
        f"  \\caption{{{_tex_format(title)}}}",
    ]
    if title_en:
        tex_lines.append(f"  % English caption: {title_en}")
    tex_lines.extend([
        f"  \\begin{{tabular}}{{{col_spec}}}",
        r"    \toprule",
    ])
    if has_group:
        grp_cells = []
        cmid_lines = []
        c = 0
        grp_map = {c0: (lbl, c1) for lbl, c0, c1 in group_headers}
        while c < ncols:
            if c in grp_map:
                lbl, c1 = grp_map[c]
                span = c1 - c + 1
                grp_cells.append(f"\\multicolumn{{{span}}}{{c}}{{{_tex_format(lbl)}}}")
                cmid_lines.append(f"\\cmidrule(lr){{{c+1}-{c1+1}}}")
                c = c1 + 1
            else:
                grp_cells.append("")
                c += 1
        tex_lines.append("    " + " & ".join(grp_cells) + r" \\")
        tex_lines.append("    " + " ".join(cmid_lines))
    tex_lines.append("    " + " & ".join(_tex_format(h) for h in headers) + r" \\")
    tex_lines.append(r"    \midrule")
    for r_i, r_vals in enumerate(rows):
        if r_i in hl_set:
            tex_lines.append(r"    \midrule")
        tex_lines.append("    " + " & ".join(_tex_format(v) for v in r_vals) + r" \\")
    tex_lines.append(r"    \bottomrule")
    tex_lines.append(r"  \end{tabular}")
    if footnote:
        tex_lines.append(f"  \\\\[3pt]\\raggedright\\footnotesize{{{_tex_format(footnote)}}}")
    tex_lines.append(r"\end{table}")
    tex_path = out_stem.with_suffix(".tex")
    tex_path.write_text("\n".join(tex_lines), encoding="utf-8")

    # ---------------------------------------------------------
    # 3. Clean Markdown (.md)
    # ---------------------------------------------------------
    md_align = {"left": ":---", "center": ":---:", "right": "---:"}
    md_lines = [f"**{title}**"]
    if title_en:
        md_lines.append(f"*{title_en}*")
    md_lines.append("")
    if has_group:
        g_row = [""] * ncols
        for lbl, c0, c1 in group_headers:
            g_row[c0] = f"**{lbl}**"
        md_lines.append("| " + " | ".join(g_row) + " |")
    md_lines.append("| " + " | ".join(str(h) for h in headers) + " |")
    md_lines.append("| " + " | ".join(md_align.get(a, ":---:") for a in col_alignments) + " |")
    for r_vals in rows:
        md_lines.append("| " + " | ".join(str(v) for v in r_vals) + " |")
    if footnote:
        md_lines.extend(["", f"*{footnote}*"])
    md_path = out_stem.with_suffix(".md")
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {"docx": docx_path, "tex": tex_path, "md": md_path}
