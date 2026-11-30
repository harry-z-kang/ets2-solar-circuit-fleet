"""Launch saved-scene verification inside the installed Blender runtime."""

from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import subprocess
from ..paths import ROOT


class Options(argparse.Namespace):
    root: Path
    blender: str | None
    views: str


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--blender", default=shutil.which("blender"))
    parser.add_argument(
        "--views",
        default="left,right,front,rear,front-left,front-right,rear-right,roof",
    )
    args = parser.parse_args(namespace=Options())
    if not args.blender:
        parser.error("Blender not on PATH; pass --blender")
    root = args.root.resolve()
    root.relative_to((ROOT / "work").resolve())
    subprocess.run(
        [
            args.blender,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("check_scene.py")),
            "--",
            str(root),
            "--views",
            args.views,
        ],
        check=True,
    )
