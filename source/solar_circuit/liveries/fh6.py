"""Build the FH6 Aero XL Van Leer sloping front stripe and lowered, larger logo.

The proportional mark spans the door and adjacent cab panel on each side.
Default uses the authored base; --calibrate projects the stripe from private PIMs.
"""

from __future__ import annotations
from ..models import FH6Layout, Vertex
from ..jsonio import load_json
from ..paths import ROOT, CONFIG, REPORTS
from ..geometry import clip, read_model
from .panels import fh6_art as art
from ..build import write_texture, package_exports
from pathlib import Path
from collections.abc import Callable
import argparse, hashlib, json
from PIL import Image, ImageDraw, ImageFilter


class Options(argparse.Namespace):
    calibrate: bool
    models: Path
    package: bool


def calibrate_front(models: Path, layout: FH6Layout) -> None:
    model = "vehicle/truck/volvo_fh_2024/cabin/globe_xl_aero_2024.pim"
    mats, parts = read_model(models / model)
    size = (4096, 4096)
    masks = {key: Image.new("L", size) for key in ["navy", "gold"]}
    draw = {key: ImageDraw.Draw(mask) for key, mask in masks.items()}
    count = 0
    for part in parts:
        if "truckpaint" not in mats[part["material"]]["effect"]:
            continue
        ss = part["streams"]
        uv = ss[part["aliases"]["_TEXCOORD1"]]
        for tri in part["triangles"]:
            poly: list[Vertex] = [
                (
                    ss["_POSITION"][i][0],
                    ss["_POSITION"][i][1],
                    ss["_POSITION"][i][2],
                    uv[i][0] * 4096,
                    uv[i][1] * 4096,
                )
                for i in tri
            ]
            for (z0, h0), (z1, h1) in zip(
                layout["stripe_profile"], layout["stripe_profile"][1:]
            ):
                cut = clip(clip(poly, lambda p: z0 - p[2]), lambda p: p[2] - z1)
                fn: Callable[[Vertex], float] = lambda p: p[1] - (
                    h0 + (p[2] - z0) * (h1 - h0) / (z1 - z0)
                )
                below = clip(cut, fn)
                if len(below) >= 3:
                    draw["navy"].polygon([(v[3], v[4]) for v in below], fill=255)
                band = clip(below, lambda p: -fn(p) - layout["gold_width_m"])
                if len(band) >= 3:
                    draw["gold"].polygon([(v[3], v[4]) for v in band], fill=255)
            count += 1
    im = Image.new("RGB", size, "white")
    for key, color, kernel in [("navy", (5, 30, 57), 7), ("gold", (179, 144, 81), 3)]:
        im.paste(color, (0, 0), masks[key].filter(ImageFilter.MaxFilter(kernel)))
    path = ROOT / "artwork/panel-bases" / f"{layout['texture']}.png"
    im.save(path)
    report = {
        "version": layout["version"],
        "model": model,
        "paint_triangles": count,
        "profile_z_height_m": layout["stripe_profile"],
        "gold_width_m": layout["gold_width_m"],
        "base_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    (REPORTS / "fh6-stripe-calibration.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibrate", action="store_true")
    parser.add_argument(
        "--models", type=Path, default=ROOT / "work/panel-refinement/converted"
    )
    parser.add_argument(
        "--package", action="store_true", help="Write a module copy under rebuilt/mods"
    )
    args = parser.parse_args(namespace=Options())
    layout = load_json(CONFIG / "liveries/fh6.json", FH6Layout)
    REPORTS.mkdir(exist_ok=True)
    if args.calibrate:
        calibrate_front(args.models, layout)
    name = layout["texture"]
    write_texture(name, art(name, layout))
    if args.package:
        for path in package_exports({name}, {"trucks"}):
            print("Rebuilt", path)
    print("Built", name, "with TK-05 / VAN LEER")


if __name__ == "__main__":
    main()
