"""Repository locations; generated exports and reports are separate from inputs."""

from __future__ import annotations
import os
from pathlib import Path

ROOT = Path(
    os.environ.get("SOLAR_CIRCUIT_ROOT", Path(__file__).resolve().parents[2])
).resolve()
CONFIG = ROOT / "config"
REPORTS = ROOT / "reports"
EXPORTS = ROOT / "rebuilt/textures"
