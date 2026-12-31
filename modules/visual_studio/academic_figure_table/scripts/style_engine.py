"""Backward-compatible shim forwarding to engines.style_core (v2.0)."""

from __future__ import annotations

import sys
from pathlib import Path

_SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(_SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(_SKILL_ROOT))

from engines.style_core import (  # noqa: E402, F401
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
