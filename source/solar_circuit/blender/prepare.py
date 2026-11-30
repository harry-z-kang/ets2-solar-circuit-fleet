"""Convert privately installed ETS2 models for local Blender inspection.

Requires the locally downloaded ConverterPIX executable. Does not install addons,
change game files or distribute models. All exports stay under ignored work/.
"""

from __future__ import annotations
from ..models import Vehicle
from ..jsonio import load_json
from ..paths import ROOT, CONFIG
from pathlib import Path
import argparse
import subprocess


class Options(argparse.Namespace):
    game_dir: Path
    converter: Path
    models: Path
    vehicle: str | None
    config: Path


WHEELS = [
    "vehicle/truck/upgrade/wheel/" + kind + "/" + axle + "_1.pim"
    for kind in ["tire", "rim"]
    for axle in ["front", "rear"]
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--game-dir",
        type=Path,
        default=Path(
            "C:/Program Files (x86)/Steam/steamapps/common/Euro Truck Simulator 2"
        ),
    )
    parser.add_argument(
        "--converter",
        type=Path,
        default=ROOT / "work/panel-refinement/converter_pix.exe",
    )
    parser.add_argument(
        "--models", type=Path, default=ROOT / "work/panel-refinement/converted"
    )
    parser.add_argument(
        "--vehicle",
        help="One vehicle key from the selected config; default all entries.",
    )
    parser.add_argument("--config", type=Path, default=CONFIG / "blender/vehicles.json")
    args = parser.parse_args(namespace=Options())
    args.models = args.models.resolve()
    args.models.relative_to((ROOT / "work").resolve())
    config = load_json(args.config, dict[str, Vehicle])
    chosen = [config[args.vehicle]] if args.vehicle else config.values()
    models = {p["model"] for vehicle in chosen for p in vehicle["parts"]} | set(WHEELS)
    models.add("vehicle/truck/volvo_fh16_2012/accessory/s_deflector/stock.pim")
    args.models.mkdir(parents=True, exist_ok=True)
    for name in sorted(models):
        target = args.models / name
        if target.exists() and target.with_suffix(".pit").exists():
            continue
        archives = ["base_share.scs", "base_vehicle.scs"]
        if "/truck/" in name:
            archives += [
                p.name
                for p in args.game_dir.glob("dlc_*.scs")
                if any(
                    (
                        v in p.stem
                        for v in [
                            "volvo_fh",
                            "iveco_sway",
                            "man_tgx",
                            "renault_etech",
                            "daf_2021",
                            "daf_xd",
                            "daf_xf_electric",
                        ]
                    )
                )
            ]
        if "/sunshld/" in name:
            archives += ["dlc_volvo_tuning_pack.scs"]
        if "/bus/" in name:
            archives += ["dlc_bus.scs"]
        command = [str(args.converter.resolve())]
        for archive in archives:
            path = args.game_dir / archive
            if not path.exists():
                raise FileNotFoundError(path)
            command += ["-b", str(path)]
        command += ["-e", str(args.models), "-m", "/" + name[:-4]]
        result = subprocess.run(command, capture_output=True, text=True)
        (args.models / (Path(name).stem + "-conversion.log")).write_text(
            result.stdout + result.stderr
        )
        target = args.models / name
        if (
            result.returncode
            or not target.exists()
            or (not target.with_suffix(".pit").exists())
        ):
            raise RuntimeError(
                "Conversion failed: "
                + name
                + "\n"
                + (result.stdout + result.stderr)[-3000:]
            )
        print("Converted", name, flush=True)


if __name__ == "__main__":
    main()
