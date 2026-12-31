"""
Academic Figure & Table Studio v2.0 — Classic Scientific Style Core (engines/style_core.py)

Models authentic 2015–2022 peer-reviewed journal typography & Origin/MATLAB/PGFPlots axis
conventions:
  - Chinese top journals (《自动化学报》《机器人》《计算机学报》《体育科学》):
      SimSun (宋体) + Times New Roman + STIX math, 4-sided closed black box, inward ticks,
      rectangular black-bordered legends, monochrome grayscale + hatch or classic restrained ink.
  - English IEEE / IJRR / Automatica / Elsevier:
      Times New Roman + STIX math, 4-sided closed black box, inward ticks, classic IEEE ink.
  - English Nature / Science / BJSM / MSSE:
      Arial / Helvetica, clean high-contrast scientific colors, open or closed axes per preset.

Strictly bans AI-slop / web-UI aesthetics (rounded cards, Morandi pastel backgrounds,
Microsoft YaHei UI fonts, decorative icons).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import matplotlib as mpl
import matplotlib.pyplot as plt

SKILL_ROOT = Path(__file__).resolve().parent.parent
MM_TO_INCH = 1.0 / 25.4


# ---------------------------------------------------------------------------
# Universal 2015–2022 Classic Journal System Baselines
# ---------------------------------------------------------------------------
JOURNAL_SYSTEMS: Dict[str, Dict] = {
    "zh_journal_mono": {
        "description": "中文权威期刊/学位论文黑白印刷经典版（宋体+Times New Roman，四边封口，内向刻度，黑白灰度+纹理）",
        "font_family": "serif",
        "fonts": ["SimSun", "Times New Roman", "STSong", "DejaVu Serif"],
        "mathtext_fontset": "stix",
        "base_fontsize": 8.5,
        "axis_linewidth": 0.70,
        "line_width": 1.15,
        "marker_size": 4.2,
        "tick_direction": "in",
        "boxed": True,
        "top_right_ticks": True,
        "grid": True,
        "legend_frame": True,
        "dpi": 300,
        "save_dpi": 600,
        "grayscale": True,
        "palette": ["#000000", "#4D4D4D", "#808080", "#B3B3B3", "#262626"],
        "bar_fills": ["#FFFFFF", "#D9D9D9", "#969696", "#4D4D4D", "#BFBFBF"],
        "linestyles": ["-", "--", "-.", ":"],
        "markers": ["o", "s", "^", "d", "v"],
        "hatches": ["", "///", "...", "\\\\\\", "xxx"],
    },
    "zh_journal_classic": {
        "description": "中文权威期刊克制经典彩版（宋体+Times New Roman，四边封口，内向刻度，经典黑/深蓝/暗红/墨绿）",
        "font_family": "serif",
        "fonts": ["SimSun", "Times New Roman", "STSong", "DejaVu Serif"],
        "mathtext_fontset": "stix",
        "base_fontsize": 8.5,
        "axis_linewidth": 0.70,
        "line_width": 1.15,
        "marker_size": 4.2,
        "tick_direction": "in",
        "boxed": True,
        "top_right_ticks": True,
        "grid": True,
        "legend_frame": True,
        "dpi": 300,
        "save_dpi": 600,
        "grayscale": False,
        "palette": ["#000000", "#003399", "#C00000", "#1E6B3A", "#6A1B9A", "#A65E00"],
        "bar_fills": ["#FFFFFF", "#D9E2F3", "#F2DCDC", "#DCECE2", "#E6E6E6"],
        "linestyles": ["-", "--", "-.", ":"],
        "markers": ["o", "s", "^", "d", "v"],
        "hatches": ["", "///", "...", "\\\\\\", "xxx"],
    },
    "en_ieee_elsevier": {
        "description": "English IEEE T-RO / TPAMI / IJRR / Automatica classic PGFPlots/MATLAB serif style",
        "font_family": "serif",
        "fonts": ["Times New Roman", "DejaVu Serif"],
        "mathtext_fontset": "stix",
        "base_fontsize": 8.5,
        "axis_linewidth": 0.70,
        "line_width": 1.15,
        "marker_size": 4.2,
        "tick_direction": "in",
        "boxed": True,
        "top_right_ticks": True,
        "grid": True,
        "legend_frame": True,
        "dpi": 300,
        "save_dpi": 600,
        "grayscale": False,
        "palette": ["#000000", "#003399", "#C00000", "#1E6B3A", "#6A1B9A", "#A65E00"],
        "bar_fills": ["#FFFFFF", "#D9E2F3", "#F2DCDC", "#DCECE2", "#D9D9D9"],
        "linestyles": ["-", "--", "-.", ":"],
        "markers": ["o", "s", "^", "d", "v"],
        "hatches": ["", "///", "...", "\\\\\\", "xxx"],
    },
    "en_nature_science": {
        "description": "English Nature / Science / BJSM / MSSE crisp sans-serif scientific style",
        "font_family": "sans-serif",
        "fonts": ["Arial", "Helvetica", "DejaVu Sans"],
        "mathtext_fontset": "dejavusans",
        "base_fontsize": 8.5,
        "axis_linewidth": 0.75,
        "line_width": 1.25,
        "marker_size": 4.2,
        "tick_direction": "out",
        "boxed": False,
        "top_right_ticks": False,
        "grid": False,
        "legend_frame": False,
        "dpi": 300,
        "save_dpi": 600,
        "grayscale": False,
        "palette": ["#005A9C", "#B83A2D", "#1E7145", "#222222", "#6A3D9A", "#B26B00"],
        "bar_fills": ["#FFFFFF", "#D6E4F0", "#EED6D3", "#D4E8DC", "#E0E0E0"],
        "linestyles": ["-", "--", "-.", ":"],
        "markers": ["o", "s", "^", "d", "v"],
        "hatches": ["", "///", "...", "\\\\\\", "xxx"],
    },
}


def load_discipline_config(discipline: str) -> Dict:
    cfg_path = SKILL_ROOT / "disciplines" / discipline / "style_config.json"
    if not cfg_path.exists():
        avail = [
            p.name
            for p in (SKILL_ROOT / "disciplines").iterdir()
            if p.is_dir() and not p.name.startswith("_")
        ]
        raise FileNotFoundError(
            f"Discipline config not found: {cfg_path}. Available disciplines: {avail}"
        )
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def get_figsize(
    width: str = "single",
    aspect: float = 0.72,
    cfg: Optional[Dict] = None,
    width_mm: Optional[float] = None,
) -> Tuple[float, float]:
    """Return (width_in, height_in) based on physical column width in millimeters."""
    if width_mm is not None:
        w_mm = float(width_mm)
    else:
        widths_mm = {"single": 85.0, "one_half": 120.0, "double": 175.0, "zh_single": 68.0, "zh_double": 145.0}
        if cfg and "column_widths_mm" in cfg:
            widths_mm.update(cfg["column_widths_mm"])
        w_mm = float(widths_mm.get(width, 85.0))
    w_in = w_mm * MM_TO_INCH
    return (round(w_in, 4), round(w_in * aspect, 4))


def apply_academic_style(
    discipline: Optional[str] = "cs-ai-robotics",
    lang: str = "zh",
    preset: Optional[str] = None,
    journal_system: Optional[str] = None,
) -> Dict:
    """
    Configure global matplotlib rcParams using either a global journal_system or
    a discipline's style_config.json preset. Returns a normalized classic style bundle.
    """
    cfg: Dict = {}
    if journal_system is not None:
        if journal_system not in JOURNAL_SYSTEMS:
            raise ValueError(f"Unknown journal_system: {journal_system}. Choose from {list(JOURNAL_SYSTEMS)}")
        p = dict(JOURNAL_SYSTEMS[journal_system])
        used_preset = journal_system
        col_widths = {"single": 85.0, "one_half": 128.0, "double": 178.0, "zh_single": 68.0, "zh_double": 145.0}
    else:
        cfg = load_discipline_config(discipline or "cs-ai-robotics")
        presets = cfg.get("presets", {})
        if preset is None:
            preset = cfg.get("default_presets", {}).get(lang)
        if preset is None:
            matched = [k for k in presets if k.startswith(lang)]
            preset = matched[0] if matched else next(iter(presets))
        if preset not in presets:
            # Backward-compatible aliases from v1.0
            alias_map = {
                "zh_cs_journal_gray": "zh_acta_mono",
                "zh_cs_journal_color": "zh_acta_classic",
                "en_ieee_neurips_minimal": "en_ieee_tro_classic",
                "en_sci_default": "en_msse_springer",
            }
            if preset in alias_map and alias_map[preset] in presets:
                preset = alias_map[preset]
            else:
                matched = [k for k in presets if k.startswith(lang)]
                preset = matched[0] if matched else next(iter(presets))
        p = dict(presets[preset])
        used_preset = preset
        col_widths = cfg.get(
            "column_widths_mm",
            {"single": 85.0, "one_half": 128.0, "double": 178.0, "zh_single": 68.0, "zh_double": 145.0},
        )

    is_serif = p.get("font_family", "serif") == "serif"
    fonts = p.get(
        "fonts",
        ["SimSun", "Times New Roman", "STSong", "DejaVu Serif"]
        if lang == "zh"
        else (["Times New Roman", "DejaVu Serif"] if is_serif else ["Arial", "Helvetica", "DejaVu Sans"]),
    )
    base_size = float(p.get("base_fontsize", 8.5))
    axis_lw = float(p.get("axis_linewidth", 0.70))
    boxed = bool(p.get("boxed", True))
    tick_dir = p.get("tick_direction", "in" if boxed else "out")
    top_right_ticks = bool(p.get("top_right_ticks", boxed and tick_dir == "in"))
    show_grid = bool(p.get("grid", boxed))
    legend_frame = bool(p.get("legend_frame", boxed))

    mpl.rcParams.update({
        "font.family": "serif" if is_serif else "sans-serif",
        "font.serif": fonts,
        "font.sans-serif": fonts,
        "axes.unicode_minus": False,
        "mathtext.fontset": p.get("mathtext_fontset", "stix" if is_serif else "dejavusans"),
        "figure.dpi": int(p.get("dpi", 300)),
        "savefig.dpi": int(p.get("save_dpi", 600)),
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "font.size": base_size,
        "axes.titlesize": base_size + 0.5,
        "axes.titleweight": "normal",
        "axes.labelsize": base_size,
        "axes.labelcolor": "#000000",
        "axes.edgecolor": "#000000",
        "axes.linewidth": axis_lw,
        "axes.spines.top": boxed,
        "axes.spines.right": boxed,
        "axes.spines.left": True,
        "axes.spines.bottom": True,
        "axes.grid": show_grid,
        "grid.color": "#CCCCCC",
        "grid.linestyle": "--",
        "grid.linewidth": 0.45,
        "grid.alpha": 0.85,
        "xtick.labelsize": base_size - 0.5,
        "ytick.labelsize": base_size - 0.5,
        "xtick.color": "#000000",
        "ytick.color": "#000000",
        "xtick.major.width": axis_lw,
        "ytick.major.width": axis_lw,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "xtick.direction": tick_dir,
        "ytick.direction": tick_dir,
        "xtick.top": top_right_ticks,
        "ytick.right": top_right_ticks,
        "legend.frameon": legend_frame,
        "legend.fancybox": False,
        "legend.edgecolor": "#000000",
        "legend.facecolor": "#FFFFFF",
        "legend.framealpha": 1.0,
        "legend.fontsize": base_size - 0.8,
        "legend.borderpad": 0.35,
        "legend.handlelength": 1.8,
        "lines.linewidth": float(p.get("line_width", 1.15)),
        "lines.markersize": float(p.get("marker_size", 4.2)),
        "hatch.linewidth": 0.55,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "savefig.facecolor": "#FFFFFF",
        "text.color": "#000000",
    })

    return {
        "discipline": discipline,
        "lang": lang,
        "preset": used_preset,
        "palette": p.get("palette", ["#000000", "#003399", "#C00000", "#1E6B3A", "#6A1B9A"]),
        "bar_fills": p.get("bar_fills", ["#FFFFFF", "#D9D9D9", "#969696", "#4D4D4D"]),
        "grayscale": bool(p.get("grayscale", False)),
        "boxed": boxed,
        "tick_direction": tick_dir,
        "top_right_ticks": top_right_ticks,
        "grid": show_grid,
        "legend_frame": legend_frame,
        "axis_linewidth": axis_lw,
        "line_width": float(p.get("line_width", 1.15)),
        "marker_size": float(p.get("marker_size", 4.2)),
        "base_fontsize": base_size,
        "linestyles": p.get("linestyles", ["-", "--", "-.", ":"]),
        "markers": p.get("markers", ["o", "s", "^", "d", "v"]),
        "hatches": p.get("hatches", ["", "///", "...", "\\\\\\", "xxx"]),
        "column_widths_mm": col_widths,
        "raw_preset": p,
        "raw_config": cfg,
    }


def configure_classic_axes(
    ax: plt.Axes,
    boxed: bool = True,
    inward_ticks: bool = True,
    top_right_ticks: bool = True,
    grid: bool = True,
    grid_axis: str = "both",
    spine_lw: float = 0.70,
) -> None:
    """Explicitly enforce Origin/MATLAB/PGFPlots classic boxed-axis appearance on an Axes."""
    for side in ("top", "right", "bottom", "left"):
        sp = ax.spines[side]
        visible = True if side in ("bottom", "left") else boxed
        sp.set_visible(visible)
        sp.set_color("#000000")
        sp.set_linewidth(spine_lw)
    ax.tick_params(
        which="both",
        direction="in" if inward_ticks else "out",
        top=bool(boxed and top_right_ticks),
        right=bool(boxed and top_right_ticks),
        width=spine_lw,
        length=3.0,
        colors="#000000",
    )
    if grid:
        ax.set_axisbelow(True)
        ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.45, color="#CCCCCC", alpha=0.85)
    else:
        ax.grid(False)


def style_legend(
    ax: plt.Axes,
    loc: str = "best",
    ncol: int = 1,
    fontsize: Optional[float] = None,
    frameon: bool = True,
    bbox_to_anchor: Optional[Tuple[float, ...]] = None,
    columnspacing: float = 1.0,
    handletextpad: float = 0.5,
) -> mpl.legend.Legend:
    """Create a classic rectangular black-bordered Origin/IEEE legend (zero rounded pills)."""
    kwargs: Dict = {
        "loc": loc,
        "ncol": ncol,
        "frameon": frameon,
        "fancybox": False,
        "edgecolor": "#000000",
        "facecolor": "#FFFFFF",
        "framealpha": 1.0,
        "borderpad": 0.35,
        "handlelength": 1.8,
        "columnspacing": columnspacing,
        "handletextpad": handletextpad,
    }
    if fontsize is not None:
        kwargs["fontsize"] = fontsize
    if bbox_to_anchor is not None:
        kwargs["bbox_to_anchor"] = bbox_to_anchor
    leg = ax.legend(**kwargs)
    if leg is not None and frameon:
        leg.get_frame().set_linewidth(0.55)
    return leg


def add_subpanel_label_bottom(
    ax: plt.Axes,
    label: str,
    y_offset: float = -0.24,
    fontsize: float = 8.5,
    fontfamily: Optional[str] = None,
) -> None:
    """
    Place classic 《自动化学报》 / IEEE centered subfigure label '(a)', '(b)' beneath x-axis.
    Always keep label concise (e.g. '(a)' or '(a) 放壶阶段变化'); detailed descriptions go in caption.
    """
    kw: Dict = {
        "transform": ax.transAxes,
        "ha": "center",
        "va": "top",
        "fontsize": fontsize,
        "fontweight": "normal",
        "color": "#000000",
        "clip_on": False,
    }
    if fontfamily:
        kw["fontfamily"] = fontfamily
    ax.text(0.5, y_offset, label, **kw)


def add_panel_label(
    ax: plt.Axes,
    label: str,
    x: float = -0.14,
    y: float = 1.08,
    fontsize: float = 10.5,
) -> None:
    """Add uppercase panel label (A, B, C...) at top-left (for Nature / Science / BJSM track)."""
    ax.text(
        x, y, label,
        transform=ax.transAxes,
        fontsize=fontsize,
        fontweight="bold",
        va="top",
        ha="left",
        color="#000000",
    )


def add_sig_bracket(
    ax: plt.Axes,
    x1: float,
    x2: float,
    y: float,
    text: str,
    h: Optional[float] = None,
    fontsize: float = 8.0,
    lw: float = 0.70,
) -> None:
    """Draw a clean publication significance bracket between x1 and x2 at height y."""
    if h is None:
        ymin, ymax = ax.get_ylim()
        h = (ymax - ymin) * 0.025
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], lw=lw, c="#000000", clip_on=False)
    ax.text((x1 + x2) / 2.0, y + h * 1.15, text, ha="center", va="bottom", fontsize=fontsize, color="#000000")


def export_figure(
    fig: plt.Figure,
    out_stem: Union[str, Path],
    formats: Tuple[str, ...] = ("png", "pdf"),
    dpi: int = 600,
    pad_inches: float = 0.04,
) -> List[Path]:
    """Save figure cleanly in raster (600 DPI PNG) and true vector (PDF/SVG) formats."""
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    saved: List[Path] = []
    for fmt in formats:
        p = out_stem.with_suffix(f".{fmt}")
        fig.savefig(
            p,
            dpi=dpi if fmt in ("png", "tiff", "tif", "jpg") else None,
            bbox_inches="tight",
            pad_inches=pad_inches,
            facecolor="#FFFFFF",
        )
        saved.append(p)
    return saved
