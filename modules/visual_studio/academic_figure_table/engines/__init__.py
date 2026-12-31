"""Academic Figure & Table Studio v2.0 — Shared Classic Scientific Rendering Engines."""

from .style_core import (
    JOURNAL_SYSTEMS,
    MM_TO_INCH,
    SKILL_ROOT,
    add_panel_label,
    add_sig_bracket,
    add_subpanel_label_bottom,
    apply_academic_style,
    configure_classic_axes,
    export_figure,
    get_figsize,
    load_discipline_config,
    style_legend,
)
from .origin_matlab_plots import (
    plot_classic_grouped_bar,
    plot_classic_heatmap,
    plot_classic_line_curve,
    plot_classic_pareto_scatter,
    plot_classic_trajectory_dual,
)
from .tikz_visio_diagrams import (
    render_classic_block_diagram,
    render_classic_bracket_tree,
    render_classic_hierarchical_taxonomy,
    render_classic_rect_tree,
)
from .three_line_table import generate_three_line_table

__all__ = [
    "JOURNAL_SYSTEMS",
    "MM_TO_INCH",
    "SKILL_ROOT",
    "load_discipline_config",
    "get_figsize",
    "apply_academic_style",
    "configure_classic_axes",
    "add_subpanel_label_bottom",
    "add_panel_label",
    "add_sig_bracket",
    "style_legend",
    "export_figure",
    "plot_classic_line_curve",
    "plot_classic_grouped_bar",
    "plot_classic_trajectory_dual",
    "plot_classic_pareto_scatter",
    "plot_classic_heatmap",
    "render_classic_bracket_tree",
    "render_classic_rect_tree",
    "render_classic_hierarchical_taxonomy",
    "render_classic_block_diagram",
    "generate_three_line_table",
]
