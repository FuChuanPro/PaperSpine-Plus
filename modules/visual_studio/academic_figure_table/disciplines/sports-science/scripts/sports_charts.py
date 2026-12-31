"""
Sports Science Sub-Skill — Publication-Grade Bilingual Chart Library
Implements the Top 6 empirical quantitative chart families discovered from 455
authoritative 2016-2026 sports science papers (931 figures):
  1. plot_bar_with_points()   — Grouped Bar + Individual Data Points + SD + Sig Brackets
  2. plot_biomech_waveform()  — 0-100% Normalized Gait/Stance Waveform + ±SD Band + SPM1d Bar
  3. plot_paired_pre_post()   — Paired Pre-Post Individual Trajectories (Spaghetti) + Mean ± SD
  4. plot_bland_altman()      — Wearable/IMU/GPS Bland-Altman Agreement Plot (Bias + LoA + 95% CI)
  5. plot_forest()            — Meta-Analysis Forest Plot (Hedges' g / SMD + 95% CI + Diamond + I²)
  6. plot_athlete_radar()     — Multi-Dimensional Athlete Physical Profile Radar Chart
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np

# Ensure shared style_engine is importable regardless of working directory
SHARED_SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"
if str(SHARED_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SHARED_SCRIPTS))

from style_engine import add_sig_bracket, apply_academic_style, get_figsize


# ---------------------------------------------------------------------
# 1. Grouped Bar + Individual Data Points + Mean ± SD (Replaces Dynamite Plots!)
# ---------------------------------------------------------------------
def plot_bar_with_points(
    data: Dict[str, Dict[str, Sequence[float]]],
    ylabel: str,
    title: str = "",
    lang: str = "en",
    preset: Optional[str] = None,
    width: str = "single",
    aspect: float = 0.78,
    sig_pairs: Optional[Sequence[Tuple[int, int, str]]] = None,
    ax: Optional[plt.Axes] = None,
    seed: int = 42,
):
    """
    data format: {condition_or_time: {group_name: [individual_values...]}}
    Example: {"Pre": {"HIIT": [...], "CON": [...]}, "Post": {"HIIT": [...], "CON": [...]}}
    sig_pairs: list of (bar_flat_idx_1, bar_flat_idx_2, label) e.g. [(0, 2, "**"), (2, 3, "*")]
    """
    st = apply_academic_style("sports-science", lang=lang, preset=preset)
    created = ax is None
    if created:
        fig, ax = plt.subplots(figsize=get_figsize(width, aspect))
    else:
        fig = ax.figure

    rng = np.random.default_rng(seed)
    conds = list(data.keys())
    groups = list(data[conds[0]].keys())
    n_cond = len(conds)
    n_grp = len(groups)

    x_base = np.arange(n_cond)
    bar_w = min(0.72 / n_grp, 0.34)
    offsets = (np.arange(n_grp) - (n_grp - 1) / 2.0) * (bar_w + 0.04)

    bar_centers = []
    bar_tops = []

    for g_i, grp in enumerate(groups):
        color = st["palette"][g_i % len(st["palette"])]
        hatch = st["hatches"][g_i % len(st["hatches"])] if st["grayscale"] else ""
        for c_i, cond in enumerate(conds):
            vals = np.asarray(data[cond][grp], dtype=float)
            mean = float(np.mean(vals))
            sd = float(np.std(vals, ddof=1))
            xpos = x_base[c_i] + offsets[g_i]
            bar_centers.append((c_i, g_i, xpos))
            bar_tops.append(max(mean + sd, float(np.max(vals))))

            ax.bar(
                xpos, mean, width=bar_w,
                color=color, alpha=0.35 if not st["grayscale"] else 0.28,
                edgecolor=color, linewidth=1.1,
                hatch=hatch,
                label=grp if c_i == 0 else None,
                zorder=2,
            )
            ax.errorbar(
                xpos, mean, yerr=sd, fmt="none",
                ecolor="#111111", elinewidth=1.0, capsize=3.0, capthick=1.0, zorder=4
            )
            jitter = rng.uniform(-bar_w * 0.24, bar_w * 0.24, size=len(vals))
            ax.scatter(
                xpos + jitter, vals,
                s=18, color=color, edgecolor="white", linewidth=0.5,
                marker=st["markers"][g_i % len(st["markers"])],
                alpha=0.92, zorder=5,
            )

    ax.set_xticks(x_base)
    ax.set_xticklabels(conds)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)

    ymax = max(bar_tops)
    ymin = min(0.0, float(min(np.min(data[c][g]) for c in conds for g in groups)))
    span = ymax - ymin

    if sig_pairs:
        # Sort bar_centers by (cond_idx, group_idx) -> flat index = c_i * n_grp + g_i
        pos_map = {c_i * n_grp + g_i: xpos for c_i, g_i, xpos in bar_centers}
        cur_y = ymax + span * 0.06
        for idx1, idx2, txt in sig_pairs:
            add_sig_bracket(ax, pos_map[idx1], pos_map[idx2], cur_y, txt, h=span * 0.025)
            cur_y += span * 0.11
        ax.set_ylim(ymin, cur_y + span * 0.08)
    else:
        ax.set_ylim(ymin, ymax + span * 0.18)

    ax.legend(frameon=False, loc="upper left", ncol=min(n_grp, 3))
    return fig, ax


# ---------------------------------------------------------------------
# 2. Biomechanical / Physiological Time-Normalized Waveform + ±SD + SPM1d
# ---------------------------------------------------------------------
def plot_biomech_waveform(
    x_pct: Sequence[float],
    curves: Dict[str, Tuple[Sequence[float], Sequence[float]]],
    xlabel: str,
    ylabel: str,
    title: str = "",
    spm_intervals: Optional[Sequence[Tuple[float, float, str]]] = None,
    lang: str = "en",
    preset: Optional[str] = None,
    width: str = "single",
    aspect: float = 0.78,
    ax: Optional[plt.Axes] = None,
):
    """
    curves: {group_name: (mean_array, sd_array)}
    spm_intervals: optional list of (x_start, x_end, label) significant SPM1d clusters
    """
    st = apply_academic_style("sports-science", lang=lang, preset=preset)
    created = ax is None
    if created:
        fig, ax = plt.subplots(figsize=get_figsize(width, aspect))
    else:
        fig = ax.figure

    x = np.asarray(x_pct, dtype=float)
    y_mins, y_maxs = [], []

    for i, (name, (mean_arr, sd_arr)) in enumerate(curves.items()):
        m = np.asarray(mean_arr, dtype=float)
        s = np.asarray(sd_arr, dtype=float)
        col = st["palette"][i % len(st["palette"])]
        ls = st["linestyles"][i % len(st["linestyles"])]
        ax.plot(x, m, color=col, linestyle=ls, linewidth=1.8, label=name, zorder=3)
        ax.fill_between(x, m - s, m + s, color=col, alpha=0.18 if not st["grayscale"] else 0.15, linewidth=0, zorder=2)
        y_mins.append(float(np.min(m - s)))
        y_maxs.append(float(np.max(m + s)))

    lo, hi = min(y_mins), max(y_maxs)
    rng = hi - lo

    if spm_intervals:
        bar_y = lo - rng * 0.10
        for x0, x1, lbl in spm_intervals:
            ax.hlines(bar_y, x0, x1, colors="#111111", linewidth=3.2, zorder=5)
            ax.axvspan(x0, x1, color="#CCCCCC", alpha=0.22, zorder=1)
            ax.text((x0 + x1) / 2.0, bar_y - rng * 0.04, lbl, ha="center", va="top", fontsize=7.5, fontweight="bold")
        ax.set_ylim(lo - rng * 0.22, hi + rng * 0.12)
    else:
        ax.set_ylim(lo - rng * 0.08, hi + rng * 0.14)

    ax.set_xlim(float(x[0]), float(x[-1]))
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)
    ax.legend(frameon=False, loc="upper right")
    return fig, ax


# ---------------------------------------------------------------------
# 3. Paired Pre-Post Individual Trajectory (Spaghetti) + Mean ± SD
# ---------------------------------------------------------------------
def plot_paired_pre_post(
    pre_vals: Sequence[float],
    post_vals: Sequence[float],
    ylabel: str,
    x_labels: Tuple[str, str] = ("Pre", "Post"),
    sig_text: Optional[str] = None,
    title: str = "",
    lang: str = "en",
    preset: Optional[str] = None,
    width: str = "single",
    aspect: float = 0.88,
    ax: Optional[plt.Axes] = None,
):
    st = apply_academic_style("sports-science", lang=lang, preset=preset)
    created = ax is None
    if created:
        fig, ax = plt.subplots(figsize=get_figsize(width, aspect))
    else:
        fig = ax.figure

    pre = np.asarray(pre_vals, dtype=float)
    post = np.asarray(post_vals, dtype=float)
    c1, c2 = st["palette"][0], st["palette"][1]

    # Individual paired grey lines
    for a, b in zip(pre, post):
        ax.plot([0, 1], [a, b], color="#9E9E9E", linewidth=0.9, alpha=0.65, zorder=2)

    ax.scatter(np.zeros_like(pre), pre, s=26, color=c1, edgecolor="white", lw=0.5, zorder=3)
    ax.scatter(np.ones_like(post), post, s=26, color=c2, edgecolor="white", lw=0.5, zorder=3)

    # Group Mean ± SD offset slightly outward
    m1, s1 = float(np.mean(pre)), float(np.std(pre, ddof=1))
    m2, s2 = float(np.mean(post)), float(np.std(post, ddof=1))
    ax.errorbar(-0.18, m1, yerr=s1, fmt="o", color=c1, ecolor="#111111", capsize=3.5, ms=6, lw=1.3, zorder=5)
    ax.errorbar(1.18, m2, yerr=s2, fmt="s", color=c2, ecolor="#111111", capsize=3.5, ms=6, lw=1.3, zorder=5)
    ax.plot([-0.18, 1.18], [m1, m2], color="#111111", linestyle="--", linewidth=1.2, zorder=4)

    ax.set_xlim(-0.42, 1.42)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(list(x_labels))
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)

    all_v = np.concatenate([pre, post])
    lo, hi = float(np.min(all_v)), float(np.max(all_v))
    span = hi - lo
    if sig_text:
        add_sig_bracket(ax, 0, 1, hi + span * 0.08, sig_text, h=span * 0.03)
        ax.set_ylim(lo - span * 0.12, hi + span * 0.24)
    else:
        ax.set_ylim(lo - span * 0.12, hi + span * 0.15)
    return fig, ax


# ---------------------------------------------------------------------
# 4. Bland-Altman Agreement Plot (IMU / GPS / Wearable Validity)
# ---------------------------------------------------------------------
def plot_bland_altman(
    method_a: Sequence[float],
    method_b: Sequence[float],
    xlabel: str,
    ylabel: str,
    unit: str = "",
    title: str = "",
    lang: str = "en",
    preset: Optional[str] = None,
    width: str = "single",
    aspect: float = 0.78,
    ax: Optional[plt.Axes] = None,
):
    st = apply_academic_style("sports-science", lang=lang, preset=preset)
    created = ax is None
    if created:
        fig, ax = plt.subplots(figsize=get_figsize(width, aspect))
    else:
        fig = ax.figure

    a = np.asarray(method_a, dtype=float)
    b = np.asarray(method_b, dtype=float)
    means = (a + b) / 2.0
    diffs = a - b
    bias = float(np.mean(diffs))
    sd = float(np.std(diffs, ddof=1))
    upper = bias + 1.96 * sd
    lower = bias - 1.96 * sd

    # 95% CI bands around Bias and LoA
    n = len(diffs)
    se_bias = sd / np.sqrt(n)
    se_loa = sd * np.sqrt(3.0 / n)
    t_crit = 1.96

    c_main = st["palette"][0]
    c_loa = st["palette"][1]

    ax.axhline(0, color="#BBBBBB", linestyle=":", linewidth=0.8, zorder=1)
    ax.axhspan(bias - t_crit * se_bias, bias + t_crit * se_bias, color=c_main, alpha=0.12, zorder=1)
    ax.axhspan(upper - t_crit * se_loa, upper + t_crit * se_loa, color=c_loa, alpha=0.10, zorder=1)
    ax.axhspan(lower - t_crit * se_loa, lower + t_crit * se_loa, color=c_loa, alpha=0.10, zorder=1)

    ax.axhline(bias, color=c_main, linestyle="-", linewidth=1.4, zorder=3)
    ax.axhline(upper, color=c_loa, linestyle="--", linewidth=1.2, zorder=3)
    ax.axhline(lower, color=c_loa, linestyle="--", linewidth=1.2, zorder=3)
    ax.scatter(means, diffs, s=24, color=c_main, edgecolor="white", linewidth=0.5, alpha=0.88, zorder=4)

    x_right = float(np.max(means)) + (float(np.max(means)) - float(np.min(means))) * 0.04
    u_str = f" {unit}" if unit else ""
    lbl_bias = f"Bias = {bias:+.2f}{u_str}" if lang == "en" else f"偏倚 = {bias:+.2f}{u_str}"
    lbl_up = f"+1.96 SD = {upper:+.2f}{u_str}"
    lbl_lo = f"-1.96 SD = {lower:+.2f}{u_str}"

    txt_box = dict(facecolor="white", alpha=0.80, edgecolor="none", pad=1.2)
    ax.text(x_right, bias, lbl_bias, va="bottom", ha="right", fontsize=7.5, color=c_main, fontweight="bold", bbox=txt_box, zorder=5)
    ax.text(x_right, upper, lbl_up, va="bottom", ha="right", fontsize=7.3, color=c_loa, bbox=txt_box, zorder=5)
    ax.text(x_right, lower, lbl_lo, va="top", ha="right", fontsize=7.3, color=c_loa, bbox=txt_box, zorder=5)

    y_pad = (upper - lower) * 0.25
    ax.set_ylim(min(lower, float(np.min(diffs))) - y_pad, max(upper, float(np.max(diffs))) + y_pad)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, pad=8)
    return fig, ax


# ---------------------------------------------------------------------
# 5. Sports Science Meta-Analysis Forest Plot
# ---------------------------------------------------------------------
def plot_forest(
    studies: Sequence[str],
    effects: Sequence[float],
    ci_low: Sequence[float],
    ci_high: Sequence[float],
    weights: Sequence[float],
    pooled: Tuple[float, float, float],
    heterogeneity_text: str = "Heterogeneity: I² = 38.4%, p = 0.14",
    xlabel: str = "Hedges' g (95% CI)",
    title: str = "",
    lang: str = "en",
    preset: Optional[str] = None,
    width: str = "one_half",
    aspect: float = 0.72,
):
    st = apply_academic_style("sports-science", lang=lang, preset=preset)
    fig, ax = plt.subplots(figsize=get_figsize(width, aspect))

    n = len(studies)
    y_pos = np.arange(n, 0, -1)
    c_main = st["palette"][0]
    c_pool = st["palette"][1]

    ax.axvline(0.0, color="#444444", linestyle="--", linewidth=0.9, zorder=1)

    w_arr = np.asarray(weights, dtype=float)
    sizes = 24 + 90 * (w_arr / max(float(np.max(w_arr)), 1e-6))

    for y, eff, lo, hi, sz in zip(y_pos, effects, ci_low, ci_high, sizes):
        ax.plot([lo, hi], [y, y], color="#222222", linewidth=1.1, zorder=2)
        ax.scatter(eff, y, s=sz, marker="s", color=c_main, edgecolor="#111111", linewidth=0.5, zorder=3)

    # Pooled summary diamond at y = -0.3
    pe, plo, phi = pooled
    dy = -0.3
    diamond_x = [plo, pe, phi, pe, plo]
    diamond_y = [dy, dy + 0.28, dy, dy - 0.28, dy]
    ax.fill(diamond_x, diamond_y, color=c_pool, edgecolor="#111111", linewidth=0.8, zorder=4)
    ax.axhline(0.35, color="#888888", linewidth=0.7)

    xmin = min(min(ci_low), plo, -0.2) - 0.18
    xmax = max(max(ci_high), phi, 0.2) + 0.18
    x_text = xmax + (xmax - xmin) * 0.05

    pool_lbl = "Pooled (Random-effects)" if lang == "en" else "合并效应量（随机效应）"
    ax.set_yticks(list(y_pos) + [dy])
    ax.set_yticklabels(list(studies) + [pool_lbl])
    ax.get_yticklabels()[-1].set_fontweight("bold")

    # Right-side effect + 95% CI + weight table column
    hdr = "SMD [95% CI]  (Wt%)" if lang == "en" else "效应量 [95% CI] (权重)"
    ax.text(x_text, n + 0.65, hdr, fontsize=7.6, fontweight="bold", va="bottom", ha="left")
    for y, eff, lo, hi, w in zip(y_pos, effects, ci_low, ci_high, weights):
        ax.text(x_text, y, f"{eff:+.2f} [{lo:+.2f}, {hi:+.2f}]  ({w:.1f}%)", fontsize=7.3, va="center", ha="left")
    ax.text(x_text, dy, f"{pe:+.2f} [{plo:+.2f}, {phi:+.2f}]  (100%)", fontsize=7.5, fontweight="bold", va="center", ha="left")

    ax.set_xlim(xmin, xmax + (xmax - xmin) * 0.58)
    ax.set_ylim(dy - 0.75, n + 1.0)
    # Keep x-ticks strictly inside the forest-plot data span (not under right-hand text column)
    tick_lo = np.floor(xmin * 2) / 2.0
    tick_hi = np.ceil(xmax * 2) / 2.0
    ticks = np.arange(tick_lo, tick_hi + 0.01, 0.5)
    ticks = ticks[(ticks >= xmin - 0.05) & (ticks <= xmax + 0.05)]
    ax.set_xticks(ticks)
    ax.set_xlabel(xlabel)
    if title:
        ax.set_title(title, loc="left", pad=8)
    if heterogeneity_text:
        ax.text(0.0, -0.24, heterogeneity_text, transform=ax.transAxes, fontsize=7.6, color="#333333", va="top", ha="left")
    return fig, ax


# ---------------------------------------------------------------------
# 6. Athlete Multi-Dimensional Physical Profile Radar Chart
# ---------------------------------------------------------------------
def plot_athlete_radar(
    metrics: Sequence[str],
    profiles: Dict[str, Sequence[float]],
    r_max: float = 100.0,
    title: str = "",
    lang: str = "en",
    preset: Optional[str] = None,
    width: str = "single",
    aspect: float = 0.95,
):
    st = apply_academic_style("sports-science", lang=lang, preset=preset)
    fig, ax = plt.subplots(figsize=get_figsize(width, aspect), subplot_kw={"polar": True})

    n = len(metrics)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles += angles[:1]

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metrics, fontsize=8.0)
    ax.set_ylim(0, r_max)
    ax.set_yticks(np.linspace(r_max / 4, r_max, 4))
    ax.set_yticklabels([f"{int(v)}" for v in np.linspace(r_max / 4, r_max, 4)], fontsize=7.0, color="#666666")
    ax.grid(color="#CCCCCC", linestyle="--", linewidth=0.6)
    ax.spines["polar"].set_color("#888888")
    ax.spines["polar"].set_linewidth(0.8)

    for i, (name, vals) in enumerate(profiles.items()):
        v = list(vals) + [vals[0]]
        col = st["palette"][i % len(st["palette"])]
        ls = st["linestyles"][i % len(st["linestyles"])]
        ax.plot(angles, v, color=col, linestyle=ls, linewidth=1.7, label=name)
        ax.fill(angles, v, color=col, alpha=0.14 if not st["grayscale"] else 0.10)

    if title:
        ax.set_title(title, pad=14)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=min(len(profiles), 3))
    return fig, ax
