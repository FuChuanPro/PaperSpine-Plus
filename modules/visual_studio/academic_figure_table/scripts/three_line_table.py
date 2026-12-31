"""Backward-compatible shim forwarding to engines.three_line_table (v2.0)."""

from __future__ import annotations

import sys
from pathlib import Path

_SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(_SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(_SKILL_ROOT))

from engines.three_line_table import generate_three_line_table  # noqa: E402, F401
