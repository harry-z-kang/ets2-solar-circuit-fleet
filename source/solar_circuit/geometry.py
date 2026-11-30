"""Small read-only importer for ConverterPIX text exports; no game data bundled."""

from __future__ import annotations
from collections.abc import Sequence, Iterator, Callable
from .models import BaseVehicle, Part, Locator, Vec3, Model, Vertex, Material, Piece
from pathlib import Path
from functools import lru_cache
import re
import struct


def require_match(pattern: str, text: str, flags: int = 0) -> re.Match[str]:
    match = re.search(pattern, text, flags)
    if match is None:
        raise ValueError(f"Missing model/paint field matching {pattern!r}")
    return match


def sections(text: str, kind: str) -> Iterator[str]:
    start = 0
    while match := re.search("\\b" + kind + "\\s*\\{", text[start:]):
        begin = start + match.end()
        end, depth = (begin, 1)
        while depth:
            depth += (text[end] == "{") - (text[end] == "}")
            end += 1
        yield text[begin : end - 1]
        start = end


def number(value: str) -> float:
    return (
        struct.unpack("!f", bytes.fromhex(value[1:]))[0]
        if value.startswith("&")
        else float(value)
    )


def named(block: str) -> str:
    return require_match('Name:\\s*"([^"]+)"', block)[1]


@lru_cache(maxsize=256)
def locators(path: Path, variant: str = "default") -> dict[str, Locator]:
    path = Path(path)
    text = path.read_text()
    variants = list(sections(path.with_suffix(".pit").read_text(), "Variant"))
    selected = next(
        (v for v in variants if named(v).lower() == variant.lower()), variants[0]
    )
    visible = {
        named(p)
        for p in sections(selected, "Part")
        if re.search("Value:\\s*\\(\\s*1\\s*\\)", p)
    }
    indices: set[int] = set()
    for part in sections(text, "Part"):
        if named(part) in visible:
            match = re.search("^[ \\t]*Locators:[ \\t]*([^\\r\\n]*)", part, re.M)
            if match:
                indices.update(map(int, match[1].split()))
    result: dict[str, Locator] = {}
    for block in sections(text, "Locator"):
        index = int(require_match("\\bIndex:\\s*(\\d+)", block)[1])
        if index not in indices:
            continue
        result[named(block)] = {
            "position": [
                number(v)
                for v in require_match(r"Position:\s*\(([^)]+)", block)[1].split()
            ],
            "rotation": [
                number(v)
                for v in require_match(r"Rotation:\s*\(([^)]+)", block)[1].split()
            ],
        }
    return result


def transform(
    point: Sequence[float], locator: Locator | None, direction: bool = False
) -> Vec3:
    if not locator:
        return (point[0], point[1], point[2])
    w, x, y, z = locator["rotation"]
    vx, vy, vz = point
    tx, ty, tz = (2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx))
    offset = (0, 0, 0) if direction else locator["position"]
    return (
        vx + w * tx + y * tz - z * ty + offset[0],
        vy + w * ty + z * tx - x * tz + offset[1],
        vz + w * tz + x * ty - y * tx + offset[2],
    )


def attachment(models: Path, config: BaseVehicle, part: Part) -> Locator | None:
    """Resolve a native pin, including accessories attached to other accessories."""
    pin = part.get("locator")
    if not pin:
        return None
    root = part.get("locator_root")
    if root == "chassis":
        parent = next((p for p in config["parts"] if p.get("wheel_root")))
    elif root and root.startswith("part:"):
        parent = next((p for p in config["parts"] if p.get("locator") == root[5:]))
    else:
        parent = next((p for p in config["parts"] if p["model"] == config["main"]))
    child = locators(Path(models) / parent["model"], parent.get("variant", "default"))[
        pin
    ]
    mount = attachment(models, config, parent)
    if not mount:
        return child
    a, b, c, d = mount["rotation"]
    e, f, g, h = child["rotation"]
    return {
        "position": transform(child["position"], mount),
        "rotation": (
            a * e - b * f - c * g - d * h,
            a * f + b * e + c * h - d * g,
            a * g - b * h + c * e + d * f,
            a * h + b * g - c * f + d * e,
        ),
    }


def triangle_indices(line: str) -> tuple[int, int, int]:
    a, b, c = map(int, line.split())
    return a, b, c


def read_model(path: Path, variant: str = "default", look: str = "default") -> Model:
    path = Path(path)
    text = path.read_text()
    traits = path.with_suffix(".pit").read_text()
    looks = list(sections(traits, "Look"))
    selected = next((b for b in looks if named(b).lower() == look.lower()), looks[0])
    materials: list[Material] = []
    for block in sections(selected, "Material"):
        attributes: dict[str, tuple[float, ...]] = {}
        for attr in sections(block, "Attribute"):
            tag = require_match('Tag:\\s*"([^"]+)"', attr)[1]
            values = re.search("Value:\\s*\\(([^)]+)", attr)
            if values and (not re.search("Format:\\s*STRING", attr)):
                attributes[tag] = tuple((number(v) for v in values[1].split()))
        textures: dict[str, str] = {}
        for tex in sections(block, "Texture"):
            tag = require_match('Tag:\\s*"([^"]+)"', tex)[1].split(":")[-1]
            textures[tag] = require_match('Value:\\s*"([^"]+)"', tex)[1]
        materials.append(
            {
                "alias": require_match('Alias:\\s*"([^"]+)"', block)[1],
                "effect": require_match('Effect:\\s*"([^"]+)"', block)[1],
                "attributes": attributes,
                "textures": textures,
            }
        )
    variants = list(sections(traits, "Variant"))
    chosen = next((b for b in variants if named(b).lower() == variant.lower()), None)
    if chosen is None:
        raise ValueError(f"{path.name}: variant {variant!r} unavailable")
    visible = {
        named(p)
        for p in sections(chosen, "Part")
        if re.search("Value:\\s*\\(\\s*1\\s*\\)", p)
    }
    indices: set[int] = set()
    for part in sections(text, "Part"):
        if named(part) in visible:
            match = re.search("^[ \\t]*Pieces:[ \\t]*([^\\r\\n]*)", part, re.M)
            if match:
                indices.update(map(int, match[1].split()))
    pieces: list[Piece] = []
    for block in sections(text, "Piece"):
        index = int(require_match("\\bIndex:\\s*(\\d+)", block)[1])
        if index not in indices:
            continue
        streams: dict[str, list[tuple[float, ...]]] = {}
        aliases: dict[str, str] = {}
        for stream in sections(block, "Stream"):
            tag = require_match('Tag:\\s*"([^"]+)"', stream)[1]
            if tag not in ["_POSITION", "_NORMAL"] and (not tag.startswith("_UV")):
                continue
            streams[tag] = [
                tuple((number(v) for v in line.split()))
                for line in re.findall("^\\s*\\d+\\s*\\(([^)]+)\\)", stream, re.M)
            ]
            alias = re.search("Aliases:\\s*([^\\n]+)", stream)
            if alias:
                for value in re.findall('"([^"]+)"', alias[1]):
                    aliases[value] = tag
        triangles = next(sections(block, "Triangles"))
        pieces.append(
            {
                "index": index,
                "material": int(require_match("\\bMaterial:\\s*(\\d+)", block)[1]),
                "streams": streams,
                "aliases": aliases,
                "triangles": [
                    triangle_indices(line)
                    for line in re.findall(
                        "^\\s*\\d+\\s*\\(([^)]+)\\)", triangles, re.M
                    )
                ],
            }
        )
    return (materials, pieces)


def clip(poly: Sequence[Vertex], fn: Callable[[Vertex], float]) -> list[Vertex]:
    result: list[Vertex] = []
    if not poly:
        return result
    previous = poly[-1]
    pv = fn(previous)
    for current in poly:
        cv = fn(current)
        if (pv <= 0) != (cv <= 0):
            frac = pv / (pv - cv)
            values = [previous[k] + frac * (current[k] - previous[k]) for k in range(5)]
            result.append((values[0], values[1], values[2], values[3], values[4]))
        if cv <= 0:
            result.append(current)
        previous, pv = (current, cv)
    return result
