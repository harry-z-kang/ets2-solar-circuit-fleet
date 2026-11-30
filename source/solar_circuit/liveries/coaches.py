"""Align both sides of the MAN/Scania logos in physical space, then package coaches.

Default rebuild uses the distributed calibration; --calibrate reads private local
PIM/PIT geometry and derives separate UV placements for each side.
"""

from __future__ import annotations
from ..models import Model, Coaches, CoachLayout, CoachSide, VolvoLayout, Vehicle
from ..jsonio import load_json
from ..paths import ROOT, CONFIG
from .panels import image_base, opposite
from ..svg import label, logo, svg
from ..build import write_texture, package_exports
from ..geometry import read_model, locators, transform
from ..svg import WHITE
import base64
from pathlib import Path
from functools import lru_cache
import argparse
import json
import re


class Options(argparse.Namespace):
    calibrate: bool
    models: Path
    package: bool


LAYOUT = CONFIG / "liveries/coaches.json"
VEHICLES = ["man-lions-coach-139", "scania-touring-137"]


@lru_cache(None)
def model(path: Path, variant: str = "default", look: str = "default") -> Model:
    return read_model(path, variant, look)


def surface_height(path: Path, x: float, q: float, side: str) -> float:
    """Model Y at a logo coordinate; q is the upright virtual side coordinate."""
    v = q if side == "left" else 4096 - q
    materials, pieces = model(path)
    hits: list[tuple[float, ...]] = []
    for piece in pieces:
        if "truckpaint" not in materials[piece["material"]]["effect"]:
            continue
        streams = piece["streams"]
        uv = streams[piece["aliases"]["_TEXCOORD1"]]
        positions = streams["_POSITION"]
        for tri in piece["triangles"]:
            a, b, c = [(uv[i][0] * 8192, uv[i][1] * 4096) for i in tri]
            if not min(a[0], b[0], c[0]) - 1e-07 <= x <= max(a[0], b[0], c[0]) + 1e-07:
                continue
            if not min(a[1], b[1], c[1]) - 1e-07 <= v <= max(a[1], b[1], c[1]) + 1e-07:
                continue
            denominator = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(denominator) < 1e-09:
                continue
            aa = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (v - c[1])) / denominator
            bb = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (v - c[1])) / denominator
            weights = (aa, bb, 1 - aa - bb)
            if min(weights) < -1e-06:
                continue
            xyz = tuple(
                (
                    sum((w * positions[i][j] for w, i in zip(weights, tri)))
                    for j in range(3)
                )
            )
            if abs(xyz[0]) > 1.1:
                hits.append(xyz)
    if not hits:
        raise ValueError(f"No painted side surface at {path.name} {side} {x},{q}")
    return max(hits, key=lambda p: abs(p[0]))[1]


def invert_height(path: Path, x: float, height: float, side: str) -> float:
    y0, y1 = (3600.0, 3800.0)
    h0, h1 = [surface_height(path, x, y, side) for y in [y0, y1]]
    y = y0 + (height - h0) * (y1 - y0) / (h1 - h0)
    for _ in range(4):
        h = surface_height(path, x, y, side)
        if abs(h - height) < 1e-07:
            break
        slope = (surface_height(path, x, y + 0.1, side) - h) / 0.1
        y += (height - h) / slope
    return y


def wheel_ground(models: Path, chassis: str) -> float:
    values: list[float] = []
    for name, locator in locators(models / chassis).items():
        match = re.fullmatch("wheel_([ab])_\\d+", name)
        if not match:
            continue
        axle = "front" if match[1] == "a" else "rear"
        variant = "left" if locator["position"][0] < 0 else "right"
        materials, pieces = model(
            models / f"vehicle/truck/upgrade/wheel/tire/{axle}_1.pim",
            variant,
            "trailmaster",
        )
        for piece in pieces:
            if "shadow" not in materials[piece["material"]]["effect"]:
                values += [
                    transform(p, locator)[1] for p in piece["streams"]["_POSITION"]
                ]
    return min(values)


def calibrate(models: Path) -> Coaches:
    baseline = load_json(LAYOUT, Coaches)
    config = load_json(CONFIG / "blender/vehicles.json", dict[str, Vehicle])
    data: Coaches = {**baseline, "coaches": {}}
    for name in VEHICLES:
        layout = baseline["coaches"][name]
        main = models / config[name]["main"]
        chassis = next(
            (p["model"] for p in config[name]["parts"] if p.get("wheel_root"))
        )
        ground = wheel_ground(models, chassis)
        reference = layout["sides"][0]["logo"]
        cx = reference[0] + reference[2] / 2
        sides: list[CoachSide] = []
        for side in ["left", "right"]:
            center = ground + data["center_above_ground_m"]
            top = invert_height(main, cx, center + data["logo_height_m"] / 2, side)
            bottom = invert_height(main, cx, center - data["logo_height_m"] / 2, side)
            width = (bottom - top) * 922 / 186
            x = cx - width / 2
            fleet = invert_height(main, cx, ground + 0.62, side)
            after = surface_height(main, cx, (top + bottom) / 2, side) - ground
            assert abs(after - 1.0) < 0.001
            sides.append(
                {
                    "side": side,
                    "logo": (x, top, width),
                    "fleet_y": fleet,
                    "fleet_size": 40 * width / 1100,
                    "measured_top_above_ground_m": surface_height(main, cx, top, side)
                    - ground,
                    "measured_center_above_ground_m": after,
                    "measured_bottom_above_ground_m": surface_height(
                        main, cx, bottom, side
                    )
                    - ground,
                }
            )
        data["coaches"][name] = {
            "fleet": layout["fleet"],
            "ground_model_y_m": ground,
            "model": config[name]["main"],
            "sides": sides,
        }
    LAYOUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return data


def artwork(name: str, layout: CoachLayout) -> str:
    size, body = image_base(name)
    for side in layout["sides"]:
        x, y, w = side["logo"]
        mark = logo(x, y, w) + label(
            x,
            side["fleet_y"],
            "TEAM TRANSPORT / " + layout["fleet"],
            side["fleet_size"],
        )
        if side["side"] == "right":
            mark = opposite(
                f'<g transform="translate({2 * x + w} 0) scale(-1 1)">{mark}</g>'
            )
        body += mark
    return svg(*size, body)


def dd_art(layout: VolvoLayout) -> str:
    size, body = image_base("volvo-9700-dd")
    x, y, w = layout["logo"]
    mark = logo(x, y, w)
    # Place the proportional mark directly on white, without a plaque.
    body += mark + opposite(
        f'<g transform="translate({2 * x + w} 0) scale(-1 1)">{mark}</g>'
    )
    cx, cy, cw = layout["car"]
    source = ROOT / "artwork" / layout["car_asset"]
    from PIL import Image

    iw, ih = Image.open(source).size
    encoded = base64.b64encode(source.read_bytes()).decode()
    car = f'<g transform="translate({2 * cx + cw} 0) scale(-1 1)"><image x="{cx}" y="{cy}" width="{cw}" height="{cw * ih / iw}" href="data:image/png;base64,{encoded}"/></g>'
    body += car + opposite(car)
    tx, ty, value = layout["caption"]
    caption = label(tx, ty, value, 36, WHITE)
    body += caption + opposite(
        f'<g transform="translate({2 * tx + 950} 0) scale(-1 1)">{caption}</g>'
    )
    return svg(*size, body)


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
    data = calibrate(args.models) if args.calibrate else load_json(LAYOUT, Coaches)
    names = set(data["coaches"]) | {"volvo-9700-dd"}
    for name, layout in data["coaches"].items():
        write_texture(name, artwork(name, layout))
        print("Built", name, flush=True)
    write_texture("volvo-9700-dd", dd_art(data["volvo"]))
    print("Built volvo-9700-dd", flush=True)
    if args.package:
        for path in package_exports(names, {"coaches"}):
            print("Rebuilt", path)


if __name__ == "__main__":
    main()
