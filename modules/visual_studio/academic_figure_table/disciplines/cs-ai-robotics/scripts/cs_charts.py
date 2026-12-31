"""
[LEGACY v1.0 MODULE — Retained for backward compatibility only]
For Academic Figure & Table Studio v2.0 (2015–2022 Classic Scientific Edition),
prefer the four shared classic engines under `engines/`:
  - engines/style_core.py
  - engines/origin_matlab_plots.py   (4-sided boxed axes, inward ticks, Origin/MATLAB style)
  - engines/tikz_visio_diagrams.py   (rx=0 Visio/TikZ block diagrams & bracket/rect trees)
  - engines/three_line_table.py      (GB/T & LaTeX booktabs pure-white bilingual tables)

Computer Science, AI, Robotics & Embodied AI Dedicated Chart & Table Library
(cs-ai-robotics sub-skill — grounded in 474 papers: 346 research + 128 surveys)

Covers BOTH Research Papers and Survey/Review Papers in restrained, low-saturation,
pure-white-background, bilingual (English / Chinese) publication styles:
  Research Track:
    1. plot_training_curves       — Multi-seed RL/DL training or scaling curves ± SD bands
    2. plot_pareto_tradeoff       — Accuracy/Success vs. Latency/FLOPs Pareto frontier scatter
    3. plot_ablation_multitask    — Multi-task benchmark & ablation grouped bar chart
    4. plot_robot_trajectory_error— Reference vs. actual tracking + error convergence subplot
    5. plot_matrix_heatmap        — Low-saturation sequential confusion/attention/transfer heatmap
  Survey / Review Track:
    6. plot_survey_taxonomy       — Horizontal hierarchical taxonomy tree (concise phrases)
    7. plot_survey_timeline       — Historical milestone evolution timeline with phase bands
    8. plot_survey_pub_trend      — Stacked annual publication trend + cumulative curve
  SOTA & Survey Three-Line Tables:
    9. generate_cs_table          — Editable .docx + LaTeX booktabs .tex + .md with **bold** best,
                                    __underline__ 2nd best, subtle Ours row tint & bilingual titles
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------
def _subtle_ygrid(ax: plt.Axes) -> None:
    ax.yaxis.grid(True, linestyle="--", linewidth=0.55, color="#E2E8EE", alpha=0.9)
    ax.set_axisbelow(True)


def _clean_spines(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#334155")
    ax.spines["bottom"].set_color("#334155")


def _get_seq_cmap(grayscale: bool = False) -> LinearSegmentedColormap:
    if grayscale:
        return LinearSegmentedColormap.from_list(
            "cs_seq_gray", ["#FFFFFF", "#E2E6EA", "#9AA5B1", "#52606D", "#1F2933"]
        )
    return LinearSegmentedColormap.from_list(
        "cs_seq_teal", ["#FFFFFF", "#E4ECEF", "#9CB8C3", "#4F7D8E", "#1F4452"]
    )


# ---------------------------------------------------------------------------
# 1. Research: Multi-Seed Training / Scaling Curves (± SD Shaded Bands)
# ---------------------------------------------------------------------------
def plot_training_curves(
    ax: plt.Axes,
    x: Sequence[float],
    series_list: Sequence[Dict],
    style: Dict,
    xlabel: str,
    ylabel: str,
    title: Optional[str] = None,
    threshold: Optional[float] = None,
    threshold_label: Optional[str] = None,
    legend_loc: str = "lower right",
    ylim: Optional[Tuple[float, float]] = None,
    seed_note: Optional[str] = None,
) -> plt.Axes:
    """
    Plot multi-seed RL/DL training or scaling curves with shaded ±SD bands.

    Each item in series_list:
        {"label": str, "mean": array, "sd": array (optional), "highlight": bool (optional)}
    """
    x_arr = np.asarray(x, dtype=float)
    pal = style["palette"]
    lstyles = style["linestyles"]
    markers = style["markers"]
    gray = style.get("grayscale", False)

    _clean_spines(ax)
    _subtle_ygrid(ax)

    markevery = max(1, len(x_arr) // 7)

    for idx, item in enumerate(series_list):
        mean = np.asarray(item["mean"], dtype=float)
        sd = np.asarray(item["sd"], dtype=float) if item.get("sd") is not None else None
        is_hl = bool(item.get("highlight", False))
        color = pal[idx % len(pal)]
        ls = "-" if is_hl else lstyles[idx % len(lstyles)]
        lw = 2.1 if is_hl else 1.45
        mk = markers[idx % len(markers)] if (gray or is_hl) else None
        zorder = 5 if is_hl else 3

        ax.plot(
            x_arr,
            mean,
            label=item["label"],
            color=color,
            linestyle=ls,
            linewidth=lw,
            marker=mk,
            markersize=3.8 if mk else 0,
            markevery=markevery,
            markerfacecolor="white" if not is_hl else color,
            markeredgewidth=0.9,
            zorder=zorder,
        )
        if sd is not None:
            ax.fill_between(
                x_arr,
                mean - sd,
                mean + sd,
                color=color,
                alpha=0.14 if is_hl else 0.10,
                linewidth=0,
                zorder=zorder - 1,
            )

    if threshold is not None:
        ax.axhline(threshold, color="#64748B", linestyle=":", linewidth=1.1, zorder=2)
        if threshold_label:
            ax.text(
                x_arr[-1] - (x_arr[-1] - x_arr[0]) * 0.015,
                threshold + (ylim[1] - ylim[0]) * 0.012 if ylim else threshold + 1.0,
                threshold_label,
                va="bottom",
                ha="right",
                fontsize=max(6.8, plt.rcParams["font.size"] - 1.2),
                color="#475569",
                style="italic",
            )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)
    if ylim:
        ax.set_ylim(ylim)
    ax.set_xlim(x_arr[0], x_arr[-1])

    ax.legend(loc=legend_loc, frameon=False, handlelength=2.0, labelspacing=0.35)

    if seed_note:
        ax.text(
            0.02,
            0.96,
            seed_note,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=max(6.8, plt.rcParams["font.size"] - 1.2),
            color="#52606D",
        )
    return ax


# ---------------------------------------------------------------------------
# 2. Research: Accuracy/Success vs. Latency/FLOPs Pareto Frontier Scatter
# ---------------------------------------------------------------------------
def plot_pareto_tradeoff(
    ax: plt.Axes,
    methods: Sequence[Dict],
    style: Dict,
    xlabel: str,
    ylabel: str,
    title: Optional[str] = None,
    hardware_note: Optional[str] = None,
    lower_x_better: bool = True,
    xlim: Optional[Tuple[float, float]] = None,
    ylim: Optional[Tuple[float, float]] = None,
    size_legend_label: Optional[str] = None,
) -> plt.Axes:
    """
    Plot accuracy/success vs. latency/FLOPs Pareto efficiency frontier.

    Each item in methods:
        {
          "name": str,
          "x": float,
          "y": float,
          "size": float (e.g. Params in M or B),
          "highlight": bool (optional),
          "offset": (dx_pt, dy_pt) (optional text offset in points)
        }
    """
    pal = style["palette"]
    _clean_spines(ax)
    _subtle_ygrid(ax)
    ax.xaxis.grid(True, linestyle="--", linewidth=0.45, color="#EDF1F5", alpha=0.8)

    xs = np.array([m["x"] for m in methods], dtype=float)
    ys = np.array([m["y"] for m in methods], dtype=float)
    raw_sizes = np.array([m.get("size", 1.0) for m in methods], dtype=float)
    # Normalize bubble area gracefully to [45, 240]
    if raw_sizes.max() > raw_sizes.min():
        norm_s = 50.0 + 185.0 * (raw_sizes - raw_sizes.min()) / (raw_sizes.max() - raw_sizes.min())
    else:
        norm_s = np.full_like(raw_sizes, 100.0)

    # Compute Pareto frontier points (minimize x if lower_x_better, maximize y)
    order = np.argsort(xs) if lower_x_better else np.argsort(-xs)
    pareto_idx = []
    best_y = -np.inf
    for idx in order:
        if ys[idx] > best_y:
            pareto_idx.append(idx)
            best_y = ys[idx]

    if len(pareto_idx) >= 2:
        ax.plot(
            xs[pareto_idx],
            ys[pareto_idx],
            linestyle="--",
            linewidth=1.2,
            color="#52657A",
            alpha=0.85,
            zorder=2,
            label="Pareto Frontier" if style["lang"] == "en" else "帕累托前沿",
        )

    for i, m in enumerate(methods):
        is_hl = bool(m.get("highlight", False))
        c = pal[1] if is_hl else pal[0]
        if style.get("grayscale", False):
            c = "#1F2933" if is_hl else "#7B8794"
        marker = "*" if is_hl else "o"
        sz = norm_s[i] * (1.55 if is_hl else 1.0)
        ax.scatter(
            m["x"],
            m["y"],
            s=sz,
            c=c,
            marker=marker,
            edgecolors="#FFFFFF" if not is_hl else "#1F2933",
            linewidths=0.9 if not is_hl else 0.7,
            alpha=0.94 if is_hl else 0.82,
            zorder=6 if is_hl else 4,
        )
        dx, dy = m.get("offset", (6, 4))
        ha = "left" if dx >= 0 else "right"
        ax.annotate(
            m["name"],
            xy=(m["x"], m["y"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=max(7.2, plt.rcParams["font.size"] - 0.8),
            fontweight="bold" if is_hl else "normal",
            color="#1F2933" if is_hl else "#334155",
            ha=ha,
            va="center",
            zorder=7,
        )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)
    if xlim:
        ax.set_xlim(xlim)
    if ylim:
        ax.set_ylim(ylim)

    # Subtle directional hint in top-left if lower_x_better (ASCII/Mathtext safe across all fonts)
    if lower_x_better:
        hint = r"$\nwarrow$ Better (Faster & Higher)" if style["lang"] == "en" else "↖ 更优区域（更快且更高）"
        ax.text(
            0.03,
            0.96,
            hint,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=max(6.8, plt.rcParams["font.size"] - 1.2),
            color="#2B5B6C" if not style.get("grayscale") else "#334155",
            fontweight="bold",
        )

    notes = []
    if size_legend_label:
        notes.append(size_legend_label)
    if hardware_note:
        notes.append(hardware_note)
    if notes:
        ax.text(
            0.97,
            0.04,
            " | ".join(notes),
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=max(6.6, plt.rcParams["font.size"] - 1.3),
            color="#52606D",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.6),
        )
    return ax


# ---------------------------------------------------------------------------
# 3. Research: Multi-Task Benchmark & Ablation Grouped Bar Chart
# ---------------------------------------------------------------------------
def plot_ablation_multitask(
    ax: plt.Axes,
    tasks: Sequence[str],
    methods_data: Sequence[Dict],
    style: Dict,
    ylabel: str,
    title: Optional[str] = None,
    ylim: Optional[Tuple[float, float]] = None,
    show_values: bool = True,
    value_fmt: str = "{:.1f}",
    use_hatch: bool = False,
    legend_ncol: int = 2,
) -> plt.Axes:
    """
    Plot multi-task benchmark or ablation grouped bar chart with ±SD error bars.

    Each item in methods_data:
        {"label": str, "means": Sequence[float], "sds": Sequence[float] (optional), "highlight": bool (optional)}
    """
    pal = style["palette"]
    hatches = style["hatches"]
    gray = style.get("grayscale", False)

    _clean_spines(ax)
    _subtle_ygrid(ax)

    n_tasks = len(tasks)
    n_methods = len(methods_data)
    x = np.arange(n_tasks, dtype=float)
    total_w = 0.78
    bar_w = total_w / n_methods

    for i, m in enumerate(methods_data):
        means = np.asarray(m["means"], dtype=float)
        sds = np.asarray(m["sds"], dtype=float) if m.get("sds") is not None else None
        is_hl = bool(m.get("highlight", False))
        offset = (i - (n_methods - 1) / 2.0) * bar_w

        # Give non-highlighted methods softer muted colors and highlight Ours clearly
        if gray:
            color = pal[i % len(pal)]
        else:
            color = pal[0] if is_hl else pal[(i + 2) % len(pal)]
            if not is_hl and n_methods <= 4:
                muted_pool = ["#CBD5E1", "#94A3B8", "#64748B", "#2B5B6C"]
                color = muted_pool[i % len(muted_pool)]

        hatch = hatches[i % len(hatches)] if (gray or use_hatch) else ""
        bars = ax.bar(
            x + offset,
            means,
            width=bar_w * 0.90,
            label=m["label"],
            color=color,
            edgecolor="#1F2933",
            linewidth=0.65 if is_hl else 0.55,
            hatch=hatch,
            zorder=3,
        )
        if sds is not None:
            ax.errorbar(
                x + offset,
                means,
                yerr=sds,
                fmt="none",
                ecolor="#1F2933",
                elinewidth=0.8,
                capsize=2.0,
                capthick=0.75,
                zorder=4,
            )

        if show_values:
            val_fs = max(5.8, plt.rcParams["font.size"] - 2.1)
            for j, b in enumerate(bars):
                top_y = means[j] + (sds[j] if sds is not None else 0.0)
                ax.text(
                    b.get_x() + b.get_width() / 2.0,
                    top_y + (ylim[1] - ylim[0]) * 0.012 if ylim else top_y + 1.0,
                    value_fmt.format(means[j]),
                    ha="center",
                    va="bottom",
                    fontsize=val_fs,
                    fontweight="bold" if is_hl else "normal",
                    color="#1F2933" if is_hl else "#475569",
                )

    ax.set_xticks(x)
    ax.set_xticklabels(tasks)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)
    if ylim:
        ax.set_ylim(ylim)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.00),
        ncol=min(legend_ncol, n_methods),
        frameon=False,
        columnspacing=0.95,
        handletextpad=0.4,
        fontsize=max(6.8, plt.rcParams["font.size"] - 1.1),
    )
    return ax


# ---------------------------------------------------------------------------
# 4. Research: Robotics Reference vs. Actual Tracking + Error Convergence
# ---------------------------------------------------------------------------
def plot_robot_trajectory_error(
    fig: plt.Figure,
    gs_slot: gridspec.SubplotSpec,
    t: Sequence[float],
    ref: Sequence[float],
    controllers: Sequence[Dict],
    style: Dict,
    xlabel: str,
    ylabel_pos: str,
    ylabel_err: str,
    title: Optional[str] = None,
    ref_label: Optional[str] = None,
    disturbance_span: Optional[Tuple[float, float]] = None,
    disturbance_label: Optional[str] = None,
    legend_loc: str = "lower left",
    ylim_pos: Optional[Tuple[float, float]] = None,
) -> Tuple[plt.Axes, plt.Axes]:
    """
    Two-row robotics control plot:
      Top: Reference (dashed) vs. Controller actual trajectories
      Bottom: Absolute tracking error convergence
    Each item in controllers:
        {"label": str, "actual": array, "error": array (optional; defaults to |actual-ref|), "highlight": bool}
    """
    sub_gs = gridspec.GridSpecFromSubplotSpec(
        2, 1, subplot_spec=gs_slot, height_ratios=[1.55, 1.0], hspace=0.14
    )
    ax_top = fig.add_subplot(sub_gs[0])
    ax_bot = fig.add_subplot(sub_gs[1], sharex=ax_top)

    t_arr = np.asarray(t, dtype=float)
    ref_arr = np.asarray(ref, dtype=float)
    pal = style["palette"]
    lstyles = style["linestyles"]
    markers = style["markers"]
    gray = style.get("grayscale", False)

    for ax in (ax_top, ax_bot):
        _clean_spines(ax)
        _subtle_ygrid(ax)

    if disturbance_span is not None:
        t0, t1 = disturbance_span
        for ax in (ax_top, ax_bot):
            ax.axvspan(t0, t1, color="#E2E8EE", alpha=0.65, zorder=1)
        if disturbance_label:
            ax_top.text(
                (t0 + t1) / 2.0,
                0.95,
                disturbance_label,
                transform=ax_top.get_xaxis_transform(),
                ha="center",
                va="top",
                fontsize=max(6.6, plt.rcParams["font.size"] - 1.3),
                color="#334155",
            )

    r_lbl = ref_label or ("Reference" if style["lang"] == "en" else "参考轨迹")
    ax_top.plot(
        t_arr, ref_arr, color="#1F2933", linestyle="--", linewidth=1.35, label=r_lbl, zorder=5
    )

    markevery = max(1, len(t_arr) // 9)
    for idx, c_item in enumerate(controllers):
        act = np.asarray(c_item["actual"], dtype=float)
        err = (
            np.asarray(c_item["error"], dtype=float)
            if c_item.get("error") is not None
            else np.abs(act - ref_arr)
        )
        is_hl = bool(c_item.get("highlight", False))
        color = pal[0] if (is_hl and not gray) else pal[(idx + 1) % len(pal)]
        if gray:
            color = "#1F2933" if is_hl else ["#64748B", "#94A3B8", "#3E4C59"][idx % 3]
        ls = "-" if is_hl else lstyles[(idx + 1) % len(lstyles)]
        lw = 1.8 if is_hl else 1.25
        mk = markers[idx % len(markers)] if gray else None

        ax_top.plot(
            t_arr,
            act,
            label=c_item["label"],
            color=color,
            linestyle=ls,
            linewidth=lw,
            marker=mk,
            markersize=3.2 if mk else 0,
            markevery=markevery,
            markerfacecolor="white",
            zorder=4 if is_hl else 3,
        )
        ax_bot.plot(
            t_arr,
            err,
            color=color,
            linestyle=ls,
            linewidth=lw,
            marker=mk,
            markersize=3.2 if mk else 0,
            markevery=markevery,
            markerfacecolor="white",
            zorder=4 if is_hl else 3,
        )

    ax_top.set_ylabel(ylabel_pos)
    if ylim_pos is not None:
        ax_top.set_ylim(ylim_pos)
    ax_bot.set_ylabel(ylabel_err)
    ax_bot.set_xlabel(xlabel)
    ax_bot.set_xlim(t_arr[0], t_arr[-1])
    ax_bot.set_ylim(bottom=0)
    plt.setp(ax_top.get_xticklabels(), visible=False)

    if title:
        ax_top.set_title(title, pad=8)

    ax_top.legend(
        loc=legend_loc,
        frameon=True,
        facecolor="white",
        edgecolor="#E2E8F0",
        framealpha=0.94,
        fontsize=max(6.6, plt.rcParams["font.size"] - 1.3),
        handlelength=1.8,
        labelspacing=0.22,
    )
    return ax_top, ax_bot


# ---------------------------------------------------------------------------
# 5. Research: Sequential Low-Saturation Heatmap (Confusion / Attention)
# ---------------------------------------------------------------------------
def plot_matrix_heatmap(
    ax: plt.Axes,
    matrix: np.ndarray,
    row_labels: Sequence[str],
    col_labels: Sequence[str],
    style: Dict,
    title: Optional[str] = None,
    cbar_label: str = "",
    fmt: str = "{:.2f}",
    vmin: Optional[float] = None,
    vmax: Optional[float] = None,
) -> plt.Axes:
    """Clean sequential slate-teal (or grayscale) heatmap with auto-contrasting cell numbers."""
    mat = np.asarray(matrix, dtype=float)
    cmap = _get_seq_cmap(style.get("grayscale", False))
    v0 = float(np.nanmin(mat)) if vmin is None else vmin
    v1 = float(np.nanmax(mat)) if vmax is None else vmax
    mid = v0 + (v1 - v0) * 0.52

    im = ax.imshow(mat, cmap=cmap, vmin=v0, vmax=v1, aspect="auto")
    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_xticklabels(col_labels, rotation=25, ha="right")
    ax.set_yticklabels(row_labels)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#CBD5E1")
        spine.set_linewidth(0.7)

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            txt_color = "#FFFFFF" if val >= mid else "#1F2933"
            ax.text(
                j,
                i,
                fmt.format(val),
                ha="center",
                va="center",
                color=txt_color,
                fontsize=max(6.8, plt.rcParams["font.size"] - 1.0),
                fontweight="bold" if i == j else "normal",
            )

    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.outline.set_edgecolor("#CBD5E1")
    cbar.outline.set_linewidth(0.6)
    if cbar_label:
        cbar.set_label(cbar_label, fontsize=max(7.2, plt.rcParams["font.size"] - 0.6))

    if title:
        ax.set_title(title, pad=8)
    return ax


# ---------------------------------------------------------------------------
# 6. Survey: Horizontal Hierarchical Taxonomy Tree (Concise & Zero Overlap)
# ---------------------------------------------------------------------------
def plot_survey_taxonomy(
    ax: plt.Axes,
    root_label: str,
    branches: Sequence[Dict],
    style: Dict,
    title: Optional[str] = None,
) -> plt.Axes:
    """
    Draw a clean horizontal taxonomy tree (Root -> L1 Categories -> L2 Leaves).

    branches format:
        [
          {
            "name": "L1 Category",
            "leaves": [("Sub-direction", "Rep. works (e.g., RT-2, OpenVLA)"), ...]
          },
          ...
        ]
    Keep all phrases concise (4-12 chars / short keywords) for publication clarity.
    """
    ax.axis("off")
    pal = style["palette"]
    gray = style.get("grayscale", False)

    # Soft tinted fills paired with restrained borders
    soft_fills = ["#F3F7F9", "#FAF5F2", "#F4F6F9", "#F2F7F5", "#F7F5F2"]
    if gray:
        soft_fills = ["#F7F8FA", "#F1F3F5", "#F7F8FA", "#F1F3F5", "#F7F8FA"]

    # Compute y-positions dynamically from total leaf slots + inter-branch gaps
    branch_gap = 0.85
    leaf_step = 1.15
    leaf_positions: List[List[float]] = []
    cur_y = 0.0
    for b_idx, br in enumerate(branches):
        ys = []
        for _ in br["leaves"]:
            ys.append(cur_y)
            cur_y -= leaf_step
        leaf_positions.append(ys)
        if b_idx < len(branches) - 1:
            cur_y -= branch_gap

    all_ys = [y for ys in leaf_positions for y in ys]
    y_min, y_max = min(all_ys), max(all_ys)
    root_y = (y_min + y_max) / 2.0

    # Column x-coordinates (in normalized data coords [0, 10.8])
    x_root, w_root = 0.12, 1.50
    x_l1, w_l1 = 2.18, 2.00
    x_l2, w_l2 = 4.78, 2.35
    x_rep, w_rep = 7.38, 3.22

    box_h_leaf = 0.80
    box_h_l1 = 1.48
    box_h_root = 2.25

    fs_base = plt.rcParams["font.size"]

    def _draw_bezier(x0, y0, x1, y1, color="#7B8794", lw=1.0):
        xm = (x0 + x1) / 2.0
        verts = [(x0, y0), (xm, y0), (xm, y1), (x1, y1)]
        codes = [mpath.Path.MOVETO, mpath.Path.CURVE4, mpath.Path.CURVE4, mpath.Path.CURVE4]
        patch = mpatches.PathPatch(
            mpath.Path(verts, codes), facecolor="none", edgecolor=color, linewidth=lw, zorder=1
        )
        ax.add_patch(patch)

    def _draw_box(x, y_center, w, h, text, fc, ec, text_color="#1F2933", bold=False, fs=fs_base, ha="center"):
        rect = mpatches.FancyBboxPatch(
            (x, y_center - h / 2.0),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.14",
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.05 if bold else 0.8,
            zorder=3,
        )
        ax.add_patch(rect)
        tx = x + w / 2.0 if ha == "center" else x + 0.14
        ax.text(
            tx,
            y_center,
            text,
            ha=ha,
            va="center",
            fontsize=fs,
            fontweight="bold" if bold else "normal",
            color=text_color,
            zorder=4,
            linespacing=1.22,
        )

    # Draw root box
    root_ec = "#1F2933"
    root_fc = "#2B5B6C" if not gray else "#2D3748"
    _draw_box(
        x_root, root_y, w_root, box_h_root, root_label,
        fc=root_fc, ec=root_ec, text_color="#FFFFFF", bold=True, fs=fs_base - 0.1
    )

    # Draw branches and leaves
    for b_idx, (br, ys) in enumerate(zip(branches, leaf_positions)):
        accent = pal[b_idx % len(pal)]
        fill = soft_fills[b_idx % len(soft_fills)]
        b_y = (min(ys) + max(ys)) / 2.0

        _draw_bezier(x_root + w_root + 0.04, root_y, x_l1 - 0.04, b_y, color=accent, lw=1.15)
        _draw_box(
            x_l1, b_y, w_l1, box_h_l1, br["name"],
            fc=fill, ec=accent, text_color="#1F2933", bold=True, fs=fs_base - 0.5
        )

        for (sub_lbl, rep_lbl), ly in zip(br["leaves"], ys):
            _draw_bezier(x_l1 + w_l1 + 0.04, b_y, x_l2 - 0.04, ly, color="#94A3B8", lw=0.85)
            _draw_box(
                x_l2, ly, w_l2, box_h_leaf, sub_lbl,
                fc="#FFFFFF", ec=accent, text_color="#1F2933", bold=False, fs=fs_base - 0.8
            )
            if rep_lbl:
                ax.plot(
                    [x_l2 + w_l2 + 0.04, x_rep - 0.04], [ly, ly],
                    color="#CBD5E1", linewidth=0.8, linestyle="-", zorder=1
                )
                _draw_box(
                    x_rep, ly, w_rep, box_h_leaf, rep_lbl,
                    fc="#F8FAFC", ec="#CBD5E1", text_color="#475569", bold=False,
                    fs=fs_base - 1.0, ha="left"
                )

    ax.set_xlim(0.0, 10.75)
    ax.set_ylim(y_min - 0.85, y_max + 0.85)
    if title:
        ax.set_title(title, pad=6)
    return ax


# ---------------------------------------------------------------------------
# 7. Survey: Historical Evolution Timeline with Phase Bands
# ---------------------------------------------------------------------------
def plot_survey_timeline(
    ax: plt.Axes,
    phases: Sequence[Dict],
    milestones: Sequence[Dict],
    style: Dict,
    title: Optional[str] = None,
) -> plt.Axes:
    """
    Draw a clean horizontal evolution timeline with era/phase bands and alternating milestone cards.

    phases:     [{"label": str, "start": float, "end": float}]
    milestones: [{"x": float, "year": str, "name": str, "tag": str, "phase_idx": int, "side": 1 or -1}]
    """
    ax.axis("off")
    pal = style["palette"]
    gray = style.get("grayscale", False)
    fs = plt.rcParams["font.size"]

    xs = [m["x"] for m in milestones]
    x_min = min(p["start"] for p in phases) - 0.4
    x_max = max(p["end"] for p in phases) + 0.4

    # Central horizontal spine arrow
    ax.annotate(
        "",
        xy=(x_max - 0.05, 0.0),
        xytext=(x_min + 0.05, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#334155", lw=1.4),
        zorder=2,
    )

    # Era / Phase subtle pill bars along bottom (y = -1.85)
    for p_idx, ph in enumerate(phases):
        accent = pal[p_idx % len(pal)]
        x0, x1 = ph["start"], ph["end"]
        bar = mpatches.FancyBboxPatch(
            (x0 + 0.05, -2.02),
            (x1 - x0) - 0.10,
            0.40,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor="#F4F7F9" if not gray else "#F1F3F5",
            edgecolor=accent,
            linewidth=0.85,
            zorder=2,
        )
        ax.add_patch(bar)
        ax.text(
            (x0 + x1) / 2.0,
            -1.82,
            ph["label"],
            ha="center",
            va="center",
            fontsize=max(6.4, fs - 1.5),
            fontweight="bold",
            color="#1F2933",
            zorder=3,
        )

    # Milestones alternating above (+1) and below (-1)
    for m_idx, m in enumerate(milestones):
        xm = m["x"]
        side = m.get("side", 1 if m_idx % 2 == 0 else -1)
        p_idx = m.get("phase_idx", 0)
        accent = pal[p_idx % len(pal)]
        stem_h = m.get("stem", 0.56)

        # Node circle on spine
        ax.scatter(
            [xm], [0.0], s=42, facecolor="#FFFFFF", edgecolor=accent, linewidth=1.6, zorder=5
        )
        # Stem line
        y_end = side * stem_h
        ax.plot([xm, xm], [0.0, y_end], color=accent, linewidth=1.0, zorder=3)

        # Card box (generous width & height for crisp padding)
        card_w = m.get("width", 2.15)
        card_h = 0.78
        y_card = y_end + (card_h / 2.0 if side > 0 else -card_h / 2.0)
        rect = mpatches.FancyBboxPatch(
            (xm - card_w / 2.0, y_card - card_h / 2.0),
            card_w,
            card_h,
            boxstyle="round,pad=0.03,rounding_size=0.10",
            facecolor="#FFFFFF",
            edgecolor=accent,
            linewidth=0.85,
            zorder=4,
        )
        ax.add_patch(rect)
        # Year + Name (bold) and concise tag (regular)
        ax.text(
            xm,
            y_card + 0.16,
            f"{m['year']} · {m['name']}",
            ha="center",
            va="center",
            fontsize=max(6.6, fs - 1.3),
            fontweight="bold",
            color="#1F2933",
            zorder=5,
        )
        ax.text(
            xm,
            y_card - 0.17,
            m["tag"],
            ha="center",
            va="center",
            fontsize=max(6.2, fs - 1.7),
            color="#52606D",
            zorder=5,
        )

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(-2.22, 1.65)
    if title:
        ax.set_title(title, pad=6)
    return ax


# ---------------------------------------------------------------------------
# 8. Survey: Literature Publication Trend (Stacked Bars + Cumulative Curve)
# ---------------------------------------------------------------------------
def plot_survey_pub_trend(
    ax: plt.Axes,
    years: Sequence[int],
    category_counts: Dict[str, Sequence[int]],
    style: Dict,
    xlabel: str,
    ylabel_bar: str,
    ylabel_cum: str,
    title: Optional[str] = None,
    inflection_events: Optional[Sequence[Tuple[int, str]]] = None,
) -> Tuple[plt.Axes, plt.Axes]:
    """Dual-axis survey bibliometric chart: stacked annual bars + cumulative growth curve."""
    pal = style["palette"]
    hatches = style["hatches"]
    gray = style.get("grayscale", False)

    _clean_spines(ax)
    _subtle_ygrid(ax)

    x = np.arange(len(years), dtype=float)
    bottom = np.zeros(len(years), dtype=float)

    for i, (cat, counts) in enumerate(category_counts.items()):
        arr = np.asarray(counts, dtype=float)
        color = pal[i % len(pal)]
        hatch = hatches[i % len(hatches)] if gray else ""
        ax.bar(
            x,
            arr,
            width=0.62,
            bottom=bottom,
            label=cat,
            color=color,
            edgecolor="#FFFFFF" if not gray else "#1F2933",
            linewidth=0.6,
            hatch=hatch,
            alpha=0.88,
            zorder=3,
        )
        bottom += arr

    cum = np.cumsum(bottom)
    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_color("#334155")
    ax2.spines["right"].set_linewidth(plt.rcParams["axes.linewidth"])

    cum_label = "Cumulative Total" if style["lang"] == "en" else "累计文献量"
    ax2.plot(
        x,
        cum,
        color="#1F2933",
        linestyle="--",
        linewidth=1.6,
        marker="o",
        markersize=3.8,
        markerfacecolor="#FFFFFF",
        markeredgewidth=1.0,
        label=cum_label,
        zorder=5,
    )

    if inflection_events:
        yr_to_idx = {int(yr): i for i, yr in enumerate(years)}
        ymax = bottom.max()
        for yr, lbl in inflection_events:
            if yr in yr_to_idx:
                ix = yr_to_idx[yr]
                ax.annotate(
                    lbl,
                    xy=(ix, bottom[ix]),
                    xytext=(ix - 0.85, bottom[ix] + ymax * 0.24),
                    ha="center",
                    va="bottom",
                    fontsize=max(6.5, plt.rcParams["font.size"] - 1.3),
                    color="#9A553A" if not gray else "#1F2933",
                    fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color="#64748B", lw=0.8, shrinkA=1, shrinkB=3),
                    zorder=6,
                )

    ax.set_xticks(x)
    ax.set_xticklabels([str(y) for y in years])
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel_bar)
    ax2.set_ylabel(ylabel_cum)
    ax.set_ylim(0, bottom.max() * 1.28)
    ax2.set_ylim(0, cum.max() * 1.18)

    if title:
        ax.set_title(title, pad=8)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(
        h1 + h2,
        l1 + l2,
        loc="upper left",
        frameon=False,
        fontsize=max(6.8, plt.rcParams["font.size"] - 1.0),
        handlelength=1.6,
        labelspacing=0.3,
    )
    return ax, ax2


# ---------------------------------------------------------------------------
# 9. CS/AI/Robotics SOTA & Survey Three-Line Table Generator
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|__[^_]+__)")


def _set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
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


def _set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top=55, bottom=55, left=85, right=85):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _format_run(run, lang: str, size_pt: float, bold: bool = False, underline: bool = False, italic: bool = False):
    run.bold = bold
    run.underline = underline
    run.italic = italic
    run.font.size = Pt(size_pt)
    run.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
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


def _add_formatted_cell_text(paragraph, text: str, lang: str, size_pt: float, default_bold: bool = False):
    """Parse **bold** and __underline__ tokens into formatted Word runs."""
    parts = _TOKEN_RE.split(str(text))
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            _format_run(paragraph.add_run(part[2:-2]), lang=lang, size_pt=size_pt, bold=True)
        elif part.startswith("__") and part.endswith("__"):
            _format_run(
                paragraph.add_run(part[2:-2]), lang=lang, size_pt=size_pt, bold=default_bold, underline=True
            )
        else:
            _format_run(paragraph.add_run(part), lang=lang, size_pt=size_pt, bold=default_bold)


def _tex_format_cell(text: str) -> str:
    """Convert **bold** -> \\textbf{} and __underline__ -> \\underline{}, escaping LaTeX specials."""
    def esc(s: str) -> str:
        return (
            s.replace("\\", r"\textbackslash{}")
            .replace("%", r"\%")
            .replace("&", r"\&")
            .replace("_", r"\_")
            .replace("#", r"\#")
            .replace("↑", r"$\uparrow$")
            .replace("↓", r"$\downarrow$")
            .replace("√", r"$\checkmark$")
            .replace("×", r"$\times$")
            .replace("○", r"$\circ$")
        )

    out = []
    for part in _TOKEN_RE.split(str(text)):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append(r"\textbf{" + esc(part[2:-2]) + "}")
        elif part.startswith("__") and part.endswith("__"):
            out.append(r"\underline{" + esc(part[2:-2]) + "}")
        else:
            out.append(esc(part))
    return "".join(out)


def generate_cs_table(
    title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    out_stem: Union[str, Path],
    lang: str = "en",
    title_en: Optional[str] = None,
    footnote: Optional[str] = None,
    group_headers: Optional[Sequence[Tuple[str, int, int]]] = None,
    col_alignments: Optional[Sequence[str]] = None,
    highlight_rows: Optional[Sequence[int]] = None,
    midrule_before_rows: Optional[Sequence[int]] = None,
) -> Dict[str, Path]:
    """
    Generate CS/AI/Robotics SOTA benchmark, Ablation, or Survey Comparison three-line tables
    simultaneously in editable .docx, LaTeX booktabs .tex, and Markdown .md.

    Inline cell markup supported:
      - **value**  -> Bold (best result in SOTA table)
      - __value__  -> Underlined (second-best result)
      - Symbols: ↑, ↓, √, ×, ○ (rendered safely in both Word and LaTeX)
    Extra CS/Chinese journal features:
      - title_en: Optional English parallel caption below Chinese title (for 《计算机学报》/《自动化学报》/《机器人》)
      - highlight_rows: 0-based body row indices shaded with subtle gray (#F2F5F7) for "Ours"
      - midrule_before_rows: 0-based body row indices preceded by a subtle 0.5pt horizontal rule
    """
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    ncols = len(headers)
    if col_alignments is None:
        col_alignments = ["left"] + ["center"] * (ncols - 1)
    hl_set = set(highlight_rows or [])
    mid_set = set(midrule_before_rows or [])

    # 1. Editable Word (.docx)
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.54)
        sec.bottom_margin = Cm(2.54)
        sec.left_margin = Cm(2.2)
        sec.right_margin = Cm(2.2)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER if lang == "zh" else WD_ALIGN_PARAGRAPH.LEFT
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2 if title_en else 4)
    _format_run(p_title.add_run(title), lang=lang, size_pt=10.0, bold=True)

    if title_en:
        p_en = doc.add_paragraph()
        p_en.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_en.paragraph_format.space_before = Pt(0)
        p_en.paragraph_format.space_after = Pt(4)
        _format_run(p_en.add_run(title_en), lang="en", size_pt=9.5, bold=True)

    has_group = bool(group_headers)
    header_rows = 2 if has_group else 1
    table = doc.add_table(rows=header_rows + len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )

    THICK = {"val": "single", "sz": 12, "color": "000000"}
    THIN = {"val": "single", "sz": 6, "color": "000000"}
    SUB_THIN = {"val": "single", "sz": 4, "color": "444444"}
    align_map = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }

    if has_group:
        covered = set()
        for label, c0, c1 in group_headers:
            cell = table.cell(0, c0)
            if c1 > c0:
                cell = cell.merge(table.cell(0, c1))
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top=50, bottom=38, left=70, right=70)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            _add_formatted_cell_text(p, label, lang=lang, size_pt=9.0, default_bold=True)
            _set_cell_borders(cell, top=THICK, bottom=SUB_THIN)
            for c in range(c0, c1 + 1):
                covered.add(c)
        for c in range(ncols):
            if c not in covered:
                cell = table.cell(0, c)
                _set_cell_borders(cell, top=THICK, bottom=None)
                _set_cell_margins(cell, top=50, bottom=38, left=70, right=70)

    h_row_idx = 1 if has_group else 0
    for c, htext in enumerate(headers):
        cell = table.cell(h_row_idx, c)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_margins(cell, top=48, bottom=52, left=70, right=70)
        p = cell.paragraphs[0]
        p.alignment = align_map.get(col_alignments[c], WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        _add_formatted_cell_text(p, htext, lang=lang, size_pt=9.0, default_bold=True)
        _set_cell_borders(cell, top=(None if has_group else THICK), bottom=THIN)

    for r_i, r_vals in enumerate(rows):
        is_last = r_i == len(rows) - 1
        top_b = SUB_THIN if r_i in mid_set else None
        bot_b = THICK if is_last else None
        for c, val in enumerate(r_vals):
            cell = table.cell(header_rows + r_i, c)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top=38, bottom=38, left=70, right=70)
            if r_i in hl_set:
                _set_cell_shading(cell, "F2F5F7")
            p = cell.paragraphs[0]
            p.alignment = align_map.get(col_alignments[c], WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            _add_formatted_cell_text(p, val, lang=lang, size_pt=8.8, default_bold=False)
            _set_cell_borders(cell, top=top_b, bottom=bot_b)

    if footnote:
        p_note = doc.add_paragraph()
        p_note.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_note.paragraph_format.space_before = Pt(4)
        p_note.paragraph_format.space_after = Pt(4)
        _format_run(p_note.add_run(footnote), lang=lang, size_pt=8.2, bold=False)

    docx_path = out_stem.with_suffix(".docx")
    doc.save(docx_path)

    # 2. LaTeX booktabs (.tex)
    col_spec = "".join(a[0] for a in col_alignments)
    tex_lines = [
        r"% Requires: \usepackage{booktabs, amssymb, colortbl, xcolor}",
        r"\begin{table*}[t]",
        r"  \centering",
        f"  \\caption{{{_tex_format_cell(title)}}}",
    ]
    if title_en:
        tex_lines.append(f"  % English parallel caption: {title_en}")
    tex_lines.extend([f"  \\begin{{tabular}}{{{col_spec}}}", r"    \toprule"])
    if has_group:
        grp_cells, cmid_lines = [], []
        c = 0
        grp_map = {c0: (lbl, c1) for lbl, c0, c1 in group_headers}
        while c < ncols:
            if c in grp_map:
                lbl, c1 = grp_map[c]
                grp_cells.append(f"\\multicolumn{{{c1 - c + 1}}}{{c}}{{{_tex_format_cell(lbl)}}}")
                cmid_lines.append(f"\\cmidrule(lr){{{c + 1}-{c1 + 1}}}")
                c = c1 + 1
            else:
                grp_cells.append("")
                c += 1
        tex_lines.append("    " + " & ".join(grp_cells) + r" \\")
        tex_lines.append("    " + " ".join(cmid_lines))
    tex_lines.append("    " + " & ".join(_tex_format_cell(h) for h in headers) + r" \\")
    tex_lines.append(r"    \midrule")
    for r_i, r_vals in enumerate(rows):
        if r_i in mid_set:
            tex_lines.append(r"    \midrule")
        prefix = r"    \rowcolor{gray!10} " if r_i in hl_set else "    "
        tex_lines.append(prefix + " & ".join(_tex_format_cell(v) for v in r_vals) + r" \\")
    tex_lines.extend([r"    \bottomrule", r"  \end{tabular}"])
    if footnote:
        tex_lines.append(f"  \\\\[4pt]\\raggedright\\footnotesize{{{_tex_format_cell(footnote)}}}")
    tex_lines.append(r"\end{table*}")
    tex_path = out_stem.with_suffix(".tex")
    tex_path.write_text("\n".join(tex_lines), encoding="utf-8")

    # 3. Markdown (.md)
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
        md_lines.append(
            "| " + " | ".join(str(v).replace("__", "<u>", 1).replace("__", "</u>", 1) for v in r_vals) + " |"
        )
    if footnote:
        md_lines.extend(["", f"*{footnote}*"])
    md_path = out_stem.with_suffix(".md")
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {"docx": docx_path, "tex": tex_path, "md": md_path}
