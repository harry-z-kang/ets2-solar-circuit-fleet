"""Build local Blender inspection scenes and render actual livery DDS textures.

solar-circuit render --vehicle volvo-9700-dd
solar-circuit render --all
Requires private ConverterPIX PIM/PIT exports; see docs/BLENDER-VISUAL-CHECK.md.
"""

from __future__ import annotations
from collections.abc import Mapping, Iterable
from ..models import Vehicle, Release
from ..jsonio import load_json
from ..paths import ROOT, CONFIG
from pathlib import Path
import argparse
import shutil
import subprocess
import zipfile


class Options(argparse.Namespace):
    vehicle: str | None
    all: bool
    blender: str | None
    config: Path
    models: Path
    output: Path
    texture_dir: Path | None
    truck_module: Path | None
    coach_module: Path | None
    views: str
    width: int
    samples: int
    flat: bool
    scene_only: bool


def required_textures(config: Mapping[str, Vehicle], keys: Iterable[str]) -> set[str]:
    names: set[str] = set()
    for key in keys:
        if name := config[key].get("texture"):
            names.add(name)
        for part in config[key]["parts"]:
            if name := part.get("texture"):
                names.add(name)
    return names


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument("--vehicle")
    select.add_argument("--all", action="store_true")
    parser.add_argument("--blender", default=shutil.which("blender"))
    parser.add_argument("--config", type=Path, default=CONFIG / "blender/vehicles.json")
    parser.add_argument(
        "--models", type=Path, default=ROOT / "work/panel-refinement/converted"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "work/blender-qa")
    parser.add_argument(
        "--texture-dir",
        type=Path,
        help="Prefer edited DDS/PNG files here; fall back to module DDS files.",
    )
    parser.add_argument("--truck-module", type=Path)
    parser.add_argument("--coach-module", type=Path)
    parser.add_argument(
        "--views",
        default="left,right,front,rear,front-left,front-right,rear-right,roof",
    )
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument(
        "--flat",
        action="store_true",
        help="Unlit paint colors; simplified non-paint materials remain shaded.",
    )
    parser.add_argument("--scene-only", action="store_true")
    args = parser.parse_args(namespace=Options())
    if not args.blender:
        parser.error("Blender not on PATH; pass --blender C:/path/to/blender.exe")
    if args.width < 320 or args.samples < 1:
        parser.error("Use width >= 320 and samples >= 1")
    config = load_json(args.config, dict[str, Vehicle])
    if args.vehicle and args.vehicle not in config:
        parser.error("Unknown vehicle in selected configuration: " + args.vehicle)
    release = load_json(CONFIG / "release.json", Release)
    args.output = args.output.resolve()
    # Models and source DDS extracts must remain inside ignored local work/.
    args.output.relative_to((ROOT / "work").resolve())
    args.output.mkdir(parents=True, exist_ok=True)
    textures = args.output / "texture-cache"
    textures.mkdir(exist_ok=True)
    chosen = list(config) if args.all else [args.vehicle] if args.vehicle else []
    needed = required_textures(config, chosen)
    for module in [
        args.truck_module or ROOT / "mods" / release["modules"]["trucks"],
        args.coach_module or ROOT / "mods" / release["modules"]["coaches"],
    ]:
        with zipfile.ZipFile(module) as archive:
            for member in archive.namelist():
                if "/gtsr_solar/" in member or member.startswith("gtsr_solar/"):
                    if member.endswith(".dds") and Path(member).stem in needed:
                        target = textures / Path(member).name
                        raw = archive.read(member)
                        if not target.exists() or target.read_bytes() != raw:
                            target.write_bytes(raw)
    for vehicle in chosen:
        command = [
            args.blender,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("scene.py")),
            "--",
            "--vehicle",
            vehicle,
            "--models",
            str(args.models.resolve()),
            "--output",
            str(args.output),
            "--config",
            str(args.config.resolve()),
            "--texture-cache",
            str(textures),
            "--views",
            args.views,
            "--width",
            str(args.width),
            "--samples",
            str(args.samples),
        ]
        if args.texture_dir:
            command += ["--texture-dir", str(args.texture_dir.resolve())]
        if args.flat:
            command += ["--flat"]
        if args.scene_only:
            command += ["--scene-only"]
        log = args.output / (vehicle + "-build.log")
        print("Blender QA:", vehicle, "| log:", log, flush=True)
        with log.open("w", encoding="utf-8") as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            print(log.read_text(encoding="utf-8")[-6000:])
            raise SystemExit(result.returncode)
        print("Saved:", args.output / vehicle, flush=True)


if __name__ == "__main__":
    main()
