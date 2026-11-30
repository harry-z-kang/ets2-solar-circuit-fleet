"""Calibrate the fleet against local SCS meshes, then rebuild our paint assets.

Calibration needs private ConverterPIX exports and extracted definitions. The
canonical SVGs contain only authored colors and marks, never game textures.
A normal rebuild uses those sources and does not require the game or Blender.
"""

from __future__ import annotations
from collections.abc import Mapping, Sequence, Iterator, Callable
from ..models import (
    FleetVehicle,
    FleetLayout,
    Part,
    Locator,
    PaintTriangle,
    Vertex,
    Vec2,
    Box,
    LogoPose,
    AccessoryCalibration,
    Release,
)
from ..geometry import require_match
from ..jsonio import load_json
from ..paths import ROOT, CONFIG, EXPORTS
from ..geometry import read_model, transform, attachment, clip
from ..paint import assignments, accessory_text
from ..svg import svg, tobj, render
from ..build import export_texture, write_texture, package_exports
from pathlib import Path
import argparse, base64, hashlib, io, json, math, re, zipfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageStat


class Options(argparse.Namespace):
    calibrate: bool
    models: Path
    game_defs: Path
    select: list[str] | None
    accessories: bool
    package: bool


RELEASE = load_json(CONFIG / "release.json", Release)
VERSION = RELEASE["version"]
NAVY = (5, 30, 57)
GOLD = (179, 144, 81)
WHITE = (255, 255, 255)
UPPER = {"mirror", "s_mirror", "f_mirror", "sunshld", "sunshield"}
LOWER = {
    "f_bumper",
    "r_bumper",
    "f_fender",
    "r_fender",
    "fender",
    "f_inlay",
    "f_intake",
    "doorstep",
    "sideskirt",
    "sideskirts",
    "s_skirt",
    "b_grill",
    "b_bumper",
    "f_bump_c",
    "f_bump_b",
    "f_bump_s",
    "f_lamp",
    "f_headl",
    "headlight",
    "f_fender_chs",
    "f_fendr_chs",
    "f_fender_cab",
    "f_inlay_chs",
    "f_inlay_cab",
    "f_light_chs",
    "f_light_bmp",
    "f_intake_chs",
    "f_intk_b_chs",
    "cab_doorstep",
    "r_fendr_top",
}


def dump(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def triangles(
    models: Path, part: Part, attachment: Locator | None = None
) -> Iterator[PaintTriangle]:
    mats, pieces = read_model(
        models / part["model"],
        part.get("variant", "default"),
        part.get("look", "default"),
    )
    for p in pieces:
        if "truckpaint" not in mats[p["material"]]["effect"]:
            continue
        s = p["streams"]
        uv = s[p["aliases"]["_TEXCOORD1"]]
        for ids in p["triangles"]:
            points = [transform(s["_POSITION"][i], attachment) for i in ids]
            normal = [transform(s["_NORMAL"][i], attachment, True) for i in ids]
            side = 0
            if (
                abs(sum((n[0] for n in normal)) / 3) > 0.72
                and abs(sum((v[0] for v in points)) / 3) > 0.8
            ):
                side = -1 if sum((v[0] for v in points)) < 0 else 1
            yield (
                [
                    (
                        points[j][0],
                        points[j][1],
                        points[j][2],
                        uv[i][0] * 4096,
                        uv[i][1] * 4096,
                    )
                    for j, i in enumerate(ids)
                ],
                side,
            )


def solve(p: Sequence[Vec2], q: Sequence[float]) -> tuple[float, float, float] | None:
    # Affine scalar field evaluated at three UV vertices.
    (x0, y0), (x1, y1), (x2, y2) = p
    det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(det) < 1e-08:
        return None
    a = ((q[1] - q[0]) * (y2 - y0) - (q[2] - q[0]) * (y1 - y0)) / det
    b = ((x1 - x0) * (q[2] - q[0]) - (x2 - x0) * (q[1] - q[0])) / det
    return (a, b, q[0] - a * x0 - b * y0)


def colors(
    tris: Sequence[PaintTriangle], height: float, size: int = 4096
) -> Image.Image:
    masks = {k: Image.new("L", (size, size)) for k in ["all", "navy", "gold"]}
    d = {k: ImageDraw.Draw(v) for k, v in masks.items()}
    for tri, _ in tris:

        def xy(p: Sequence[Vertex]) -> list[Vec2]:
            return [(v[3] * size / 4096, v[4] * size / 4096) for v in p]

        d["all"].polygon(xy(tri), fill=255)
        below = clip(tri, lambda p: p[1] - height)
        if len(below) > 2:
            d["navy"].polygon(xy(below), fill=255)
        stripe = clip(below, lambda p: height - 0.045 - p[1])
        if len(stripe) > 2:
            d["gold"].polygon(xy(stripe), fill=255)
    im = Image.new("RGB", (size, size), WHITE)
    im.paste(NAVY, (0, 0), masks["navy"].filter(ImageFilter.MaxFilter(7)))
    im.paste(GOLD, (0, 0), masks["gold"].filter(ImageFilter.MaxFilter(3)))
    return im


def logo_pose(
    tris: Sequence[PaintTriangle], height: float, relaxed: bool = False
) -> LogoPose:
    # Fit the complete mark/caption into paint visible on both sides.
    side = [
        t
        for t, s in tris
        if s
        and min((v[1] for v in t)) < height
        and (max((v[1] for v in t)) > height - 1.1)
    ]
    if not side:
        raise ValueError("No usable cab side paint")
    z0 = min((v[2] for t in side for v in t))
    z1 = max((v[2] for t in side for v in t))
    scale = 160
    w = math.ceil((z1 - z0) * scale) + 8
    h = math.ceil(1.15 * scale) + 8
    masks = {s: Image.new("L", (w, h)) for s in [-1, 1]}
    for t, s in tris:
        if not s:
            continue
        ImageDraw.Draw(masks[s]).polygon(
            [((p[2] - z0) * scale, (height - p[1]) * scale) for p in t], fill=255
        )
    common = ImageChops.darker(
        *(masks[s].filter(ImageFilter.MaxFilter(3)) for s in [-1, 1])
    )
    best = None
    for width in [1.65 - i * 0.05 for i in range(25 if relaxed else 23)]:
        hh = width * 0.285
        rw = round(width * scale)
        rh = round(hh * scale)
        for margin in (
            [0.1, 0.14, 0.18, 0.22, 0.26, 0.3, 0.34, 0.4, 0.46, 0.52]
            if relaxed
            else [0.1, 0.14, 0.18, 0.22, 0.26, 0.3, 0.34]
        ):
            yy = round(margin * scale)
            for xx in range(6, w - rw - 6, 4):
                crop = common.crop((xx, yy, xx + rw, yy + rh))
                coverage = ImageStat.Stat(crop).mean[0] / 255
                if coverage < 0.995:
                    continue
                center = z0 + (xx + rw / 2) / scale
                score = width * 10 - margin - abs(center - (z0 + z1) / 2) * 0.25
                if best is None or score > best[0]:
                    best = (score, center, width, height - margin, coverage)
        if best:
            break
    if not best and (not relaxed):
        return logo_pose(tris, height, True)
    if not best:
        raise ValueError("No unobstructed logo rectangle")
    _, center, width, top, coverage = best
    return {
        "z_center_m": round(center, 4),
        "width_m": round(width, 4),
        "top_m": round(top, 4),
        "coverage": round(coverage, 6),
    }


def project_mark(
    im: Image.Image, tris: Sequence[PaintTriangle], pose: LogoPose, caption: str
) -> None:
    mark = Image.new("RGBA", (1024, 292))
    original = Image.open(ROOT / "artwork/gtsr-logo-original.png").convert("RGBA")
    original.thumbnail((1024, 207), Image.Resampling.LANCZOS)
    mark.alpha_composite(original, (0, 0))
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 30)
    ImageDraw.Draw(mark).text((0, 226), caption, font=font, fill="white")
    center, width, top = (pose["z_center_m"], pose["width_m"], pose["top_m"])
    height = width * 292 / 1024
    for tri, side in tris:
        if not side:
            continue
        poly = tri
        planes: list[Callable[[Vertex], float]] = [
            lambda p: center - width / 2 - p[2],
            lambda p: p[2] - (center + width / 2),
            lambda p: p[1] - top,
            lambda p: top - height - p[1],
        ]
        for fn in planes:
            poly = clip(poly, fn)
        if len(poly) < 3:
            continue
        x0 = max(0, math.floor(min((p[3] for p in poly))))
        y0 = max(0, math.floor(min((p[4] for p in poly))))
        x1 = min(4096, math.ceil(max((p[3] for p in poly))) + 1)
        y1 = min(4096, math.ceil(max((p[4] for p in poly))) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        u = [
            (
                (p[2] - center) / width + 0.5
                if side < 0
                else 0.5 - (p[2] - center) / width
            )
            * 1024
            for p in tri
        ]
        v = [(top - p[1]) / height * 292 for p in tri]
        uv = [(p[3], p[4]) for p in tri]
        a = solve(uv, u)
        b = solve(uv, v)
        if not a or not b:
            continue
        tile = mark.transform(
            (x1 - x0, y1 - y0),
            Image.Transform.AFFINE,
            (
                a[0],
                a[1],
                a[2] + a[0] * x0 + a[1] * y0,
                b[0],
                b[1],
                b[2] + b[0] * x0 + b[1] * y0,
            ),
            Image.Resampling.BICUBIC,
        )
        mask = Image.new("L", tile.size)
        ImageDraw.Draw(mask).polygon([(p[3] - x0, p[4] - y0) for p in poly], fill=255)
        tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))
        im.paste(tile, (x0, y0), tile.getchannel("A"))


def roof_boxes(name: str) -> list[Box]:
    stored = load_json(CONFIG / "liveries/fleet.json", dict[str, FleetLayout])
    return (
        []
        if stored[name].get("omit_roof_cells")
        else stored[name].get("roof_boxes", [])
    )


def retain_roof(im: Image.Image, name: str) -> None:
    boxes = roof_boxes(name)
    if not boxes:
        return
    source = render((ROOT / "textures" / f"{name}.svg").read_text()).convert("RGB")
    for box in boxes:
        x0, y0, x1, y1 = map(round, box)
        im.paste(source.crop((x0, y0, x1, y1)), (x0, y0))


def export(name: str, im: Image.Image) -> bytes:
    buffer = io.BytesIO()
    im.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()
    content = svg(
        *im.size,
        f'<image x="0" y="0" width="{im.width}" height="{im.height}" href="data:image/png;base64,{encoded}"/>',
    )
    return write_texture(name, content)


def accessory_overrides(
    cfg: Mapping[str, FleetVehicle], game_defs: Path
) -> dict[str, dict[str, str]]:
    """Explicit colors avoid small accessory UVs inheriting cab lettering."""
    result: dict[str, dict[str, str]] = {}
    for v in cfg.values():
        vehicle = v["paint_definition"].split("/truck/")[1].split("/")[0]
        folder = game_defs / "def/vehicle/truck" / vehicle / "accessory"
        mapping = {}
        for category in sorted(UPPER | LOWER):
            texture = "fleet-solid-white" if category in UPPER else "fleet-solid-navy"
            for file in (folder / category).glob("*.sii"):
                match = re.search(
                    "accessory_addon\\w*_data\\s*:\\s*([^\\s{]+)", file.read_text()
                )
                if match:
                    mapping[category + "." + match[1].split(".")[0]] = texture
        result[
            v["paint_definition"].replace("/paint_job/", "/paint_job/accessory/")
        ] = mapping
        for part in v["parts"]:
            category = part.get("category", part.get("locator"))
            if category in UPPER:
                part["texture"] = "fleet-solid-white"
            elif category in LOWER:
                part["texture"] = "fleet-solid-navy"
    return result


def calibrate_accessories(
    cfg: dict[str, FleetVehicle],
    layouts: Mapping[str, FleetLayout],
    models: Path,
    game_defs: Path,
) -> tuple[dict[str, dict[str, str]], dict[str, AccessoryCalibration]]:
    overrides = accessory_overrides(cfg, game_defs)
    created: dict[str, AccessoryCalibration] = {}
    for key, v in cfg.items():
        h = layouts[v["texture"]]["stripe_height_m"]
        vehicle = v["paint_definition"].split("/truck/")[1].split("/")[0]
        target = overrides[
            v["paint_definition"].replace("/paint_job/", "/paint_job/accessory/")
        ]
        if "gtsrh8" in v["paint_definition"]:
            chassis = next((p for p in v["parts"] if p.get("wheel_root")))
            ts = list(triangles(models, chassis))
            if ts:
                if max((q[1] for t, _ in ts for q in t)) < h - 0.045:
                    name = "fleet-solid-navy"
                else:
                    signature = hashlib.sha256(
                        json.dumps(
                            [
                                chassis["model"],
                                chassis.get("variant", "default"),
                                chassis.get("look", "default"),
                            ]
                        ).encode()
                    ).hexdigest()[:6]
                    name = (
                        "fleet_"
                        + vehicle.replace(".", "_")
                        + "_chassis_"
                        + signature
                        + "_"
                        + str(round(h * 1000))
                    )
                    if name not in created:
                        export(name, colors(ts, h, 1024))
                        created[name] = {
                            "model": chassis["model"],
                            "variant": chassis.get("variant", "default"),
                            "look": chassis.get("look", "default"),
                            "stripe_height_m": h,
                            "paint_uv_alias": "_TEXCOORD1",
                            "kind": "heavy chassis",
                        }
                text = (
                    game_defs
                    / "def/vehicle/truck"
                    / vehicle
                    / "chassis"
                    / (v["chassis_id"] + ".sii")
                ).read_text()
                short = require_match(
                    "accessory_chassis_data\\s*:\\s*([^\\s{]+)", text
                )[1].split(".")[0]
                chassis["accessory_id"] = "chassis." + short
                chassis["texture"] = name
        for p in v["parts"]:
            cat = p.get("category", p.get("locator"))
            if (
                not cat
                or cat in UPPER | LOWER
                or (cat == "cab_door" and p.get("texture") == v["texture"])
            ):
                continue
            # Resolve attachment pins from the visible native variant.
            mount = attachment(models, v, p)
            ts = list(triangles(models, p, mount))
            if not ts:
                continue
            low = min((q[1] for t, _ in ts for q in t))
            high = max((q[1] for t, _ in ts for q in t))
            if high < h - 0.045:
                name = "fleet-solid-navy"
            elif low > h:
                name = "fleet-solid-white"
            else:
                signature = hashlib.sha256(
                    json.dumps(
                        [
                            p["model"],
                            p.get("variant", "default"),
                            p.get("look", "default"),
                        ]
                    ).encode()
                ).hexdigest()[:6]
                name = (
                    "fleet_"
                    + vehicle.replace(".", "_")
                    + "_"
                    + cat
                    + "_"
                    + signature
                    + "_"
                    + str(round(h * 1000))
                )
                if name not in created:
                    export(name, colors(ts, h, 1024))
                    created[name] = {
                        "model": p["model"],
                        "variant": p.get("variant", "default"),
                        "look": p.get("look", "default"),
                        "stripe_height_m": h,
                        "paint_uv_alias": "_TEXCOORD1",
                    }
            p["texture"] = name
            for file in (
                game_defs / "def/vehicle/truck" / vehicle / "accessory" / cat
            ).glob("*.sii"):
                text = file.read_text()
                model = re.search('exterior_model:\\s*"([^"]+)"', text)
                ident = re.search("accessory_addon\\w*_data\\s*:\\s*([^\\s{]+)", text)
                if (
                    model
                    and ident
                    and (model[1].lstrip("/").replace(".pmd", ".pim") == p["model"])
                ):
                    target[cat + "." + ident[1].split(".")[0]] = name
        for part in v["parts"]:
            ident = part.get("accessory_id")
            texture = part.get("texture")
            if ident and texture:
                target[ident] = texture
        dump(CONFIG / "liveries/fleet-accessories.json", overrides)
        dump(CONFIG / "liveries/fleet-accessory-calibration.json", created)
        dump(CONFIG / "blender/fleet-vehicles.json", cfg)
        print("Accessory calibration", key, flush=True)
    return (overrides, created)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument(
        "--models", type=Path, default=ROOT / "work/panel-refinement/converted"
    )
    ap.add_argument("--game-defs", type=Path, default=ROOT / "work/fleet-qa/game")
    ap.add_argument(
        "--select", action="append", help="Texture basename; repeat to select cabins"
    )
    ap.add_argument(
        "--accessories",
        action="store_true",
        help="Recalibrate accessory colors/routing from local models and definitions",
    )
    ap.add_argument(
        "--package",
        action="store_true",
        help="Also write module copies under rebuilt/mods",
    )
    a = ap.parse_args(namespace=Options())
    cfg = load_json(CONFIG / "blender/fleet-vehicles.json", dict[str, FleetVehicle])
    layout_path = CONFIG / "liveries/fleet.json"
    layouts = load_json(layout_path, dict[str, FleetLayout])
    names = {v["texture"] for v in cfg.values()}
    if a.select and set(a.select) - names:
        ap.error("Unknown fleet textures: " + ", ".join(sorted(set(a.select) - names)))
    done: set[str] = set()
    for v in cfg.values():
        name = v["texture"]
        if a.accessories or name in done or (a.select and name not in a.select):
            continue
        done.add(name)
        if a.calibrate:
            ts = list(triangles(a.models, v["parts"][0]))
            for part in v["parts"]:
                if (
                    part.get("category", part.get("locator")) == "cab_door"
                    and part.get("texture") == name
                ):
                    ts.extend(triangles(a.models, part, attachment(a.models, v, part)))
            layout = layouts[name]
            height = layout["stripe_height_m"]
            manual = layout.get("logo_manual")
            pose: LogoPose = (
                manual.copy() if manual is not None else logo_pose(ts, height)
            )
            offset = layout.get("logo_offset_m", [0, 0])
            pose["z_center_m"] = round(pose["z_center_m"] + offset[0], 4)
            pose["top_m"] = round(pose["top_m"] + offset[1], 4)
            if any(offset) and "coverage" in pose:
                pose["fit_coverage_before_offset"] = pose.pop("coverage")
            im = colors(ts, height)
            retain_roof(im, name)
            project_mark(im, ts, pose, layout["caption"])
            export(name, im)
            layout["logo"] = pose
        else:
            export_texture(name)
        print("Built", name, flush=True)
    if a.calibrate:
        dump(layout_path, layouts)
    if a.accessories:
        calibrate_accessories(cfg, layouts, a.models, a.game_defs)
    if a.package:
        overrides = load_json(
            CONFIG / "liveries/fleet-accessories.json", dict[str, dict[str, str]]
        )
        aux = load_json(
            CONFIG / "liveries/fleet-accessory-calibration.json",
            dict[str, AccessoryCalibration],
        )
        selected = done | set(aux) | {"fleet-solid-white", "fleet-solid-navy"}
        for name in selected - done:
            export_texture(name)
        with zipfile.ZipFile(ROOT / "mods" / RELEASE["modules"]["trucks"]) as z:
            extra: dict[str, bytes] = {}
            for member, mapping in overrides.items():
                actual = (
                    assignments(z.read(member).decode())
                    if member in z.namelist()
                    else {}
                )
                actual.update(mapping)
                extra[member] = accessory_text(actual).encode()
        for name in set(aux) | {"fleet-solid-white", "fleet-solid-navy"}:
            extra["gtsr_solar/" + name + ".dds"] = (
                EXPORTS / f"{name}.dds"
            ).read_bytes()
            extra["gtsr_solar/" + name + ".tobj"] = tobj("gtsr_solar/" + name + ".dds")
        for path in package_exports(selected, {"trucks"}, {"trucks": extra}):
            print("Rebuilt", path)


if __name__ == "__main__":
    main()
