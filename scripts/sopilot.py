#!/usr/bin/env python3
"""Run the SOPilot skill script from the repository root."""

from __future__ import annotations

import runpy
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "sopilot"
    / "scripts"
    / "sopilot.py"
)

runpy.run_path(str(SCRIPT), run_name="__main__")
