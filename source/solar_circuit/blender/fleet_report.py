"""Build a local four-view gallery for the remaining truck inspection scenes."""

from __future__ import annotations
from ..models import FleetVehicle
from ..jsonio import load_json
from ..paths import ROOT, CONFIG
from pathlib import Path
import argparse, html, math
from PIL import Image, ImageDraw


class Options(argparse.Namespace):
    output: Path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=ROOT / "work/truck-fleet")
    a = p.parse_args(namespace=Options())
    out = a.output.resolve()
    out.relative_to((ROOT / "work").resolve())
    out.mkdir(parents=True, exist_ok=True)
    cfg = load_json(CONFIG / "blender/fleet-vehicles.json", dict[str, FleetVehicle])
    rows: list[str] = []
    boards: list[str] = []
    items = list(cfg.items())
    for index in range(math.ceil(len(items) / 4)):
        subset = items[index * 4 : index * 4 + 4]
        board = Image.new("RGB", (1600, 360 * len(subset)), "white")
        d = ImageDraw.Draw(board)
        for row, (key, v) in enumerate(subset):
            paths: list[tuple[str, str]] = []
            for col, view in enumerate(["left", "right", "front-left", "front-right"]):
                path = out / key / "studio" / (view + ".png")
                if not path.exists():
                    continue
                im = Image.open(path).convert("RGB")
                w, h = im.size
                if view == "left":
                    im = im.crop((0, 0, int(w * 0.55), int(h * 0.96)))
                elif view == "right":
                    im = im.crop((int(w * 0.45), 0, w, int(h * 0.96)))
                elif view == "front-left":
                    im = im.crop(
                        (int(w * 0.08), int(h * 0.08), int(w * 0.7), int(h * 0.97))
                    )
                else:
                    im = im.crop(
                        (int(w * 0.3), int(h * 0.08), int(w * 0.92), int(h * 0.97))
                    )
                im.thumbnail((396, 326))
                board.paste(im, (col * 400, row * 360 + 28))
                paths.append((view, path.relative_to(out).as_posix()))
            d.text((8, row * 360 + 5), key + " / " + v["cabin_id"], fill="black")
            rows.append(
                "<section><h2>"
                + html.escape(key)
                + "</h2><div>"
                + "".join(
                    (
                        '<a href="'
                        + path
                        + '"><img src="'
                        + path
                        + '" alt="'
                        + view
                        + '"><span>'
                        + view
                        + "</span></a>"
                        for view, path in paths
                    )
                )
                + "</div></section>"
            )
        target = out / f"review-{index:02}.jpg"
        board.save(target, quality=92)
        boards.append(target.name)
    page = (
        '<!doctype html><meta charset="utf-8"><title>Solar Circuit truck fleet Blender review</title><style>body{font:16px system-ui;margin:32px;background:#eef1f4;color:#051e39}h2{font-size:18px}section{background:white;padding:16px;margin:20px 0}section div{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}img{width:100%}span{display:block}a{color:inherit}</style><h1>Truck fleet: 76 inspection assemblies</h1><p>Blender studio renders using actual DDS paint. Approximate SCS materials, opaque glazing and reference wheels. These are inspection assemblies, not saved game profiles.</p>'
        + "".join(rows)
    )
    (out / "index.html").write_text(page, encoding="utf-8")
    print("Built", len(boards), "review boards and", out / "index.html")


if __name__ == "__main__":
    main()
