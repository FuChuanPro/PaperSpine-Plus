"""
Academic Figure & Table Studio v2.0 — Classic Origin / MATLAB / PGFPlots Engine
(engines/origin_matlab_plots.py)

Models 2015–2022 peer-reviewed scientific plots directly verified against:
  - 《自动化学报》2022 (黄艳龙等, Fig. 2, 5, 6)
  - IEEE T-RO 2022 (Lauri et al., Fig. 2)
  - IEEE TPAMI 2021 (De Lange et al., Fig. 2)

Visual signatures:
  - 4-sided closed pure-black boxed axes (0.70 pt) + inward short ticks
  - Subtle dashed gray grid (#CCCCCC, 0.45 pt)
  - Crisp 1.0–1.25 pt lines + classic hollow/filled markers (o, s, ^, d, v)
  - Pure black-outlined bars with monochrome/classic fills + diagonal hatches ("", "///", "...", "xxx")
  - Rectangular black-bordered legend (fancybox=False, lw=0.55 pt)
  - Centered subfigure labels '(a)' '(b)' beneath x-axis
  - Zero web-blog / AI-slop gimmicks (no lollipops, no rounded cards, no Morandi pastels)
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence, Tuple, Union

import matplotlib.pyplot as plt
import numpy as np

from .style_core import (
    add_subpanel_label_bottom,
    configure_classic_axes,
    style_legend,
)


def plot_classic_line_curve(
    ax: plt.Axes,
    series: Sequence[Dict],
    style: Dict,
    xlabel: str,
    ylabel: str,
    title: Optional[str] = None,
    xlim: Optional[Tuple[float, float]] = None,
    ylim: Optional[Tuple[float, float]] = None,
    xticks: Optional[Sequence[float]] = None,
    xticklabels: Optional[Sequence[str]] = None,
    yticks: Optional[Sequence[float]] = None,
    legend_loc: Optional[str] = "best",
    legend_ncol: int = 1,
    legend_bbox: Optional[Tuple[float, ...]] = None,
    sublabel: Optional[str] = None,
    sublabel_y: float = -0.24,
    grid: bool = True,
    boxed: Optional[bool] = None,
    annotate_points: bool = False,
    annotate_fmt: str = "{:.0f}",
    reference_lines: Optional[Sequence[Dict]] = None,
) -> plt.Axes:
    """
    Plot classic Origin/MATLAB/PGFPlots multi-series line + marker curves.

    Each entry in `series` supports:
        name (str): Legend label
        x (array-like): X values
        y (array-like): Y mean/point values
        ystd (array-like, optional): ±SD band (shaded at low alpha)
        yerr (array-like, optional): Vertical error bars
        color (str, optional): Override classic color
        ls (str, optional): Linestyle ('-', '--', '-.', ':')
        marker (str, optional): Marker ('o', 's', '^', 'd', 'v', or '')
        hollow (bool, optional): White marker face for print clarity (default alternating/True)
        lw (float, optional): Line width (default style['line_width'])
        ms (float, optional): Marker size (default style['marker_size'])
        annotate_offsets (list of (dx, dy) pt tuples, optional)
    """
    use_boxed = style.get("boxed", True) if boxed is None else boxed
    configure_classic_axes(
        ax,
        boxed=use_boxed,
        inward_ticks=(style.get("tick_direction", "in") == "in"),
        top_right_ticks=style.get("top_right_ticks", use_boxed),
        grid=grid,
        spine_lw=style.get("axis_linewidth", 0.70),
    )

    palette = style.get("palette", ["#000000", "#003399", "#C00000", "#1E6B3A"])
    linestyles = style.get("linestyles", ["-", "--", "-.", ":"])
    markers = style.get("markers", ["o", "s", "^", "d", "v"])
    default_lw = style.get("line_width", 1.15)
    default_ms = style.get("marker_size", 4.2)

    if reference_lines:
        for rl in reference_lines:
            axis_type = rl.get("axis", "h")
            val = rl["value"]
            kw = {
                "color": rl.get("color", "#666666"),
                "linestyle": rl.get("ls", ":"),
                "linewidth": rl.get("lw", 0.75),
                "zorder": 1,
            }
            if axis_type == "h":
                ax.axhline(val, **kw)
            else:
                ax.axvline(val, **kw)
            if rl.get("label"):
                if axis_type == "h":
                    ax.text(
                        rl.get("text_x", 0.98),
                        val,
                        rl["label"],
                        transform=ax.get_yaxis_transform(),
                        ha="right",
                        va="bottom",
                        fontsize=style.get("base_fontsize", 8.5) - 1.2,
                        color="#333333",
                    )

    for idx, s in enumerate(series):
        x = np.asarray(s["x"], dtype=float)
        y = np.asarray(s["y"], dtype=float)
        color = s.get("color", palette[idx % len(palette)])
        ls = s.get("ls", linestyles[idx % len(linestyles)])
        marker = s.get("marker", markers[idx % len(markers)])
        lw = float(s.get("lw", default_lw))
        ms = float(s.get("ms", default_ms))
        hollow = s.get("hollow", (idx % 2 == 1) if style.get("grayscale", False) else True)
        mfc = "#FFFFFF" if hollow else color

        if "ystd" in s and s["ystd"] is not None:
            ystd = np.asarray(s["ystd"], dtype=float)
            ax.fill_between(
                x, y - ystd, y + ystd,
                color=color,
                alpha=0.14 if not style.get("grayscale", False) else 0.16,
                linewidth=0,
                zorder=2,
            )

        if "yerr" in s and s["yerr"] is not None:
            yerr = np.asarray(s["yerr"], dtype=float)
            ax.errorbar(
                x, y, yerr=yerr,
                label=s.get("name"),
                color=color,
                linestyle=ls,
                linewidth=lw,
                marker=marker if marker else None,
                markersize=ms,
                markerfacecolor=mfc,
                markeredgecolor=color,
                markeredgewidth=0.85,
                elinewidth=0.70,
                capsize=2.3,
                capthick=0.70,
                zorder=4,
            )
        else:
            ax.plot(
                x, y,
                label=s.get("name"),
                color=color,
                linestyle=ls,
                linewidth=lw,
                marker=marker if marker else None,
                markersize=ms,
                markerfacecolor=mfc,
                markeredgecolor=color,
                markeredgewidth=0.85,
                zorder=4,
            )

        if annotate_points or s.get("annotate", False):
            offsets = s.get("annotate_offsets", [(0, 5)] * len(x))
            fmt = s.get("annotate_fmt", annotate_fmt)
            for j, (xj, yj) in enumerate(zip(x, y)):
                dx, dy = offsets[j] if j < len(offsets) else (0, 5)
                ax.annotate(
                    fmt.format(yj),
                    xy=(xj, yj),
                    xytext=(dx, dy),
                    textcoords="offset points",
                    ha="center",
                    va="bottom" if dy >= 0 else "top",
                    fontsize=style.get("base_fontsize", 8.5) - 1.2,
                    color="#000000",
                    fontfamily="Times New Roman",
                )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=4)
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    if xticks is not None:
        ax.set_xticks(xticks)
    if xticklabels is not None:
        ax.set_xticklabels(xticklabels)
    if yticks is not None:
        ax.set_yticks(yticks)

    if legend_loc is not None and any(s.get("name") for s in series):
        style_legend(
            ax,
            loc=legend_loc,
            ncol=legend_ncol,
            frameon=style.get("legend_frame", use_boxed),
            bbox_to_anchor=legend_bbox,
        )

    if sublabel:
        add_subpanel_label_bottom(ax, sublabel, y_offset=sublabel_y, fontsize=style.get("base_fontsize", 8.5))

    return ax


def plot_classic_grouped_bar(
    ax: plt.Axes,
    categories: Sequence[str],
    groups: Sequence[Dict],
    style: Dict,
    xlabel: str = "",
    ylabel: str = "",
    title: Optional[str] = None,
    ylim: Optional[Tuple[float, float]] = None,
    yticks: Optional[Sequence[float]] = None,
    legend_loc: Optional[str] = "best",
    legend_ncol: int = 1,
    legend_bbox: Optional[Tuple[float, ...]] = None,
    sublabel: Optional[str] = None,
    sublabel_y: float = -0.24,
    grid: bool = True,
    boxed: Optional[bool] = None,
    show_values: bool = True,
    value_fmt: str = "{:.0f}",
    bar_width: Optional[float] = None,
    x_rotation: float = 0.0,
    horizontal: bool = False,
    show_zero_marker: bool = True,
) -> plt.Axes:
    """
    Plot classic Origin/MATLAB sharp black-outlined grouped (or single-series) bar chart
    with print-safe monochrome/classic fills + diagonal hatches ('', '///', '...', 'xxx').

    Each entry in `groups` supports:
        name (str): Series legend name
        values (Sequence[float]): Numeric bar heights/lengths (one per category)
        yerr (Sequence[float], optional): Error bars
        facecolor (str, optional): Fill color (defaults to style['bar_fills'])
        hatch (str, optional): Hatch pattern (defaults to style['hatches'])
        edgecolor (str, optional): Outline color (default '#000000')
        value_labels (Sequence[str], optional): Custom exact strings printed above/beside bars
    """
    use_boxed = style.get("boxed", True) if boxed is None else boxed
    configure_classic_axes(
        ax,
        boxed=use_boxed,
        inward_ticks=(style.get("tick_direction", "in") == "in"),
        top_right_ticks=style.get("top_right_ticks", use_boxed),
        grid=grid,
        grid_axis="x" if horizontal else "y",
        spine_lw=style.get("axis_linewidth", 0.70),
    )

    n_cat = len(categories)
    n_grp = len(groups)
    idx_pos = np.arange(n_cat, dtype=float)
    if bar_width is None:
        bar_width = min(0.56, 0.72 / max(n_grp, 1)) if n_grp > 1 else 0.50

    # Anti-moire defaults: solid gray for 1-2 series; sparse '//' hatch only for 3+ series
    default_fills = ["#CFCFCF"] if n_grp == 1 else (["#FFFFFF", "#9E9E9E"] if n_grp == 2 else style.get("bar_fills", ["#FFFFFF", "#D9D9D9", "#969696", "#4D4D4D"]))
    default_hatches = [""] if n_grp <= 2 else ["", "//", "...", "\\\\", "xx"]

    for g_i, grp in enumerate(groups):
        vals = np.asarray(grp["values"], dtype=float)
        offset = (g_i - (n_grp - 1) / 2.0) * bar_width
        pos = idx_pos + offset
        fc = grp.get("facecolor", default_fills[g_i % len(default_fills)])
        ec = grp.get("edgecolor", "#000000")
        ht = grp.get("hatch", default_hatches[g_i % len(default_hatches)])
        yerr = grp.get("yerr")
        err_kw = {"elinewidth": 0.70, "capsize": 2.2, "capthick": 0.70, "ecolor": "#000000"}

        if horizontal:
            bars = ax.barh(
                pos, vals, height=bar_width * 0.92,
                xerr=yerr,
                error_kw=err_kw if yerr is not None else None,
                label=grp.get("name"),
                color=fc,
                edgecolor=ec,
                linewidth=0.68,
                hatch=ht,
                zorder=3,
            )
        else:
            bars = ax.bar(
                pos, vals, width=bar_width * 0.92,
                yerr=yerr,
                error_kw=err_kw if yerr is not None else None,
                label=grp.get("name"),
                color=fc,
                edgecolor=ec,
                linewidth=0.68,
                hatch=ht,
                zorder=3,
            )
            # Explicit zero-value baseline indicator so real 0.0 measurements never look like missing data
            if show_zero_marker:
                for bar, v in zip(bars, vals):
                    if not np.isnan(v) and abs(v) < 1e-12:
                        bx0 = bar.get_x() + bar.get_width() * 0.08
                        bx1 = bar.get_x() + bar.get_width() * 0.92
                        bxc = bar.get_x() + bar.get_width() / 2.0
                        ax.plot([bx0, bx1], [0.0, 0.0], color="#000000", linewidth=2.0, solid_capstyle="butt", zorder=5, clip_on=False)
                        ax.plot(bxc, 0.0, marker="s", markersize=2.6, markerfacecolor="#FFFFFF", markeredgecolor="#000000", markeredgewidth=0.75, zorder=6, clip_on=False)

        if show_values:
            custom_labels = grp.get("value_labels")
            for b_i, (bar, v) in enumerate(zip(bars, vals)):
                if np.isnan(v):
                    continue
                txt = custom_labels[b_i] if (custom_labels and b_i < len(custom_labels)) else value_fmt.format(v)
                err_add = float(yerr[b_i]) if (yerr is not None and not np.isnan(yerr[b_i])) else 0.0
                if horizontal:
                    ax.text(
                        v + err_add, bar.get_y() + bar.get_height() / 2.0,
                        f" {txt}",
                        ha="left", va="center",
                        fontsize=style.get("base_fontsize", 8.5) - 1.2,
                        color="#000000",
                        fontfamily="Times New Roman",
                    )
                else:
                    ax.annotate(
                        txt,
                        xy=(bar.get_x() + bar.get_width() / 2.0, v + err_add),
                        xytext=(0, 2.5 if v >= 0 else -8.5),
                        textcoords="offset points",
                        ha="center", va="bottom" if v >= 0 else "top",
                        fontsize=style.get("base_fontsize", 8.5) - 1.2,
                        color="#000000",
                        fontfamily="Times New Roman",
                    )

    if horizontal:
        ax.set_yticks(idx_pos)
        ax.set_yticklabels(categories)
        ax.invert_yaxis()
        if xlabel:
            ax.set_xlabel(xlabel)
        if ylabel:
            ax.set_ylabel(ylabel)
        if ylim is not None:
            ax.set_xlim(*ylim)
    else:
        ax.set_xticks(idx_pos)
        ax.set_xticklabels(categories, rotation=x_rotation, ha="right" if x_rotation else "center")
        if xlabel:
            ax.set_xlabel(xlabel)
        if ylabel:
            ax.set_ylabel(ylabel)
        if ylim is not None:
            ax.set_ylim(*ylim)
        if yticks is not None:
            ax.set_yticks(yticks)

    if title:
        ax.set_title(title, pad=4)

    if legend_loc is not None and n_grp > 1 and any(g.get("name") for g in groups):
        style_legend(
            ax,
            loc=legend_loc,
            ncol=legend_ncol,
            frameon=style.get("legend_frame", use_boxed),
            bbox_to_anchor=legend_bbox,
        )

    if sublabel:
        add_subpanel_label_bottom(ax, sublabel, y_offset=sublabel_y, fontsize=style.get("base_fontsize", 8.5))

    return ax


def plot_classic_trajectory_dual(
    ax_top: plt.Axes,
    ax_bot: plt.Axes,
    t: Sequence[float],
    ref: Sequence[float],
    actual: Sequence[float],
    error: Sequence[float],
    style: Dict,
    xlabel: str = r"$t\ /\ \mathrm{s}$",
    ylabel_top: str = r"$p\ /\ \mathrm{m}$",
    ylabel_bot: str = r"$e\ /\ \mathrm{mm}$",
    legend_labels: Tuple[str, str] = ("期望轨迹", "实际轨迹"),
    disturbance_span: Optional[Tuple[float, float]] = None,
    disturbance_label: Optional[str] = None,
    sublabels: Optional[Tuple[str, str]] = ("(a)", "(b)"),
) -> Tuple[plt.Axes, plt.Axes]:
    """
    Classic 《自动化学报》2022 Fig. 5–6 / IEEE T-RO stacked reference-actual trajectory + tracking error plot.
    """
    pal = style.get("palette", ["#000000", "#003399", "#C00000"])
    c_ref = "#000000"
    c_act = pal[1] if len(pal) > 1 and not style.get("grayscale", False) else "#4D4D4D"

    plot_classic_line_curve(
        ax_top,
        series=[
            {"name": legend_labels[0], "x": t, "y": ref, "color": c_ref, "ls": "--", "marker": "", "lw": 1.15},
            {"name": legend_labels[1], "x": t, "y": actual, "color": c_act, "ls": "-", "marker": "", "lw": 1.15},
        ],
        style=style,
        xlabel="",
        ylabel=ylabel_top,
        legend_loc="best",
        sublabel=sublabels[0] if sublabels else None,
        sublabel_y=-0.16,
    )

    plot_classic_line_curve(
        ax_bot,
        series=[
            {"name": None, "x": t, "y": error, "color": "#000000", "ls": "-", "marker": "", "lw": 1.05},
        ],
        style=style,
        xlabel=xlabel,
        ylabel=ylabel_bot,
        legend_loc=None,
        reference_lines=[{"axis": "h", "value": 0.0, "color": "#555555", "ls": ":", "lw": 0.70}],
        sublabel=sublabels[1] if sublabels else None,
        sublabel_y=-0.26,
    )

    if disturbance_span is not None:
        t0, t1 = disturbance_span
        for ax in (ax_top, ax_bot):
            ax.axvspan(t0, t1, color="#E6E6E6", alpha=0.65, zorder=0)
        if disturbance_label:
            ax_top.text(
                (t0 + t1) / 2.0, 0.94, disturbance_label,
                transform=ax_top.get_xaxis_transform(),
                ha="center", va="top",
                fontsize=style.get("base_fontsize", 8.5) - 1.2,
                color="#000000",
            )
    return ax_top, ax_bot


def plot_classic_pareto_scatter(
    ax: plt.Axes,
    points: Sequence[Dict],
    style: Dict,
    xlabel: str,
    ylabel: str,
    frontier_indices: Optional[Sequence[int]] = None,
    xlim: Optional[Tuple[float, float]] = None,
    ylim: Optional[Tuple[float, float]] = None,
    sublabel: Optional[str] = None,
    sublabel_y: float = -0.24,
    boxed: Optional[bool] = None,
) -> plt.Axes:
    """
    Classic closed-box efficiency-vs-performance Pareto scatter plot (zero gaudy bubbles).
    Each entry in `points`: {name, x, y, group (optional), dx (pt), dy (pt), highlight (bool)}
    """
    use_boxed = style.get("boxed", True) if boxed is None else boxed
    configure_classic_axes(
        ax,
        boxed=use_boxed,
        inward_ticks=(style.get("tick_direction", "in") == "in"),
        top_right_ticks=style.get("top_right_ticks", use_boxed),
        grid=True,
        spine_lw=style.get("axis_linewidth", 0.70),
    )

    palette = style.get("palette", ["#000000", "#003399", "#C00000", "#1E6B3A"])
    markers = style.get("markers", ["o", "s", "^", "d", "v"])
    group_map: Dict[str, int] = {}

    if frontier_indices:
        fx = [points[i]["x"] for i in frontier_indices]
        fy = [points[i]["y"] for i in frontier_indices]
        order = np.argsort(fx)
        ax.plot(
            [fx[i] for i in order], [fy[i] for i in order],
            linestyle="--", linewidth=0.85, color="#555555", zorder=2,
            label="Pareto frontier",
        )

    plotted_groups = set()
    for pt in points:
        g = pt.get("group", "Methods")
        if g not in group_map:
            group_map[g] = len(group_map)
        g_idx = group_map[g]
        color = palette[g_idx % len(palette)]
        mk = "*" if pt.get("highlight") else markers[g_idx % len(markers)]
        ms = 7.5 if pt.get("highlight") else 4.8
        mfc = color if pt.get("highlight") else "#FFFFFF"
        lbl = g if g not in plotted_groups else None
        plotted_groups.add(g)

        ax.plot(
            pt["x"], pt["y"],
            linestyle="none",
            marker=mk,
            markersize=ms,
            markerfacecolor=mfc,
            markeredgecolor=color,
            markeredgewidth=0.95,
            label=lbl,
            zorder=4,
        )
        ax.annotate(
            pt["name"],
            xy=(pt["x"], pt["y"]),
            xytext=(pt.get("dx", 4), pt.get("dy", 3)),
            textcoords="offset points",
            fontsize=style.get("base_fontsize", 8.5) - 1.2,
            fontweight="bold" if pt.get("highlight") else "normal",
            color="#000000",
        )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if xlim:
        ax.set_xlim(*xlim)
    if ylim:
        ax.set_ylim(*ylim)
    if len(group_map) > 1 or frontier_indices:
        style_legend(ax, loc="best", frameon=style.get("legend_frame", use_boxed))
    if sublabel:
        add_subpanel_label_bottom(ax, sublabel, y_offset=sublabel_y, fontsize=style.get("base_fontsize", 8.5))
    return ax


def plot_classic_heatmap(
    ax: plt.Axes,
    matrix: Union[np.ndarray, Sequence[Sequence[float]]],
    xlabels: Sequence[str],
    ylabels: Sequence[str],
    style: Dict,
    cbar_label: str = "",
    fmt: str = "{:.1f}",
    cmap: Optional[str] = None,
    vmin: Optional[float] = None,
    vmax: Optional[float] = None,
    sublabel: Optional[str] = None,
    sublabel_y: float = -0.24,
) -> plt.Axes:
    """Classic print-safe monochrome or single-hue navy boxed matrix heatmap (zero rainbow/jet)."""
    arr = np.asarray(matrix, dtype=float)
    use_cmap = cmap or ("Greys" if style.get("grayscale", False) else "Blues")
    im = ax.imshow(arr, cmap=use_cmap, aspect="auto", vmin=vmin, vmax=vmax)

    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_color("#000000")
        ax.spines[side].set_linewidth(style.get("axis_linewidth", 0.70))

    ax.set_xticks(np.arange(len(xlabels)))
    ax.set_xticklabels(xlabels)
    ax.set_yticks(np.arange(len(ylabels)))
    ax.set_yticklabels(ylabels)
    ax.tick_params(direction="out", length=2.5, width=0.65, top=False, right=False)

    # Crisp thin internal grid lines
    ax.set_xticks(np.arange(-0.5, len(xlabels), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(ylabels), 1), minor=True)
    ax.grid(which="minor", color="#888888", linestyle="-", linewidth=0.45)
    ax.tick_params(which="minor", bottom=False, left=False)

    lo = float(np.nanmin(arr)) if vmin is None else vmin
    hi = float(np.nanmax(arr)) if vmax is None else vmax
    thresh = lo + 0.58 * (hi - lo)
    for r in range(arr.shape[0]):
        for c in range(arr.shape[1]):
            v = arr[r, c]
            if np.isnan(v):
                continue
            ax.text(
                c, r, fmt.format(v),
                ha="center", va="center",
                fontsize=style.get("base_fontsize", 8.5) - 1.0,
                color="#FFFFFF" if v >= thresh else "#000000",
                fontfamily="Times New Roman",
            )

    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cbar.outline.set_edgecolor("#000000")
    cbar.outline.set_linewidth(0.65)
    cbar.ax.tick_params(direction="in", width=0.6, length=2.5, labelsize=style.get("base_fontsize", 8.5) - 0.8)
    if cbar_label:
        cbar.set_label(cbar_label, fontsize=style.get("base_fontsize", 8.5) - 0.5)

    if sublabel:
        add_subpanel_label_bottom(ax, sublabel, y_offset=sublabel_y, fontsize=style.get("base_fontsize", 8.5))
    return ax
