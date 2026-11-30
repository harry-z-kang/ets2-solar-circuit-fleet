"""Export canonical SVG artwork and update copies of the approved modules."""
import argparse
import json
import zipfile
from .archives import update_archive
from .dds import encode_dds
from .paths import ROOT, CONFIG, EXPORTS
from .svg import render


def export_texture(name, content=None):
    """Return a DDS export without creating duplicate authored assets."""
    if content is None:
        content = (ROOT / "textures" / f"{name}.svg").read_text(encoding="utf-8")
    image = render(content)
    w, h = image.size
    if w & (w - 1) or h & (h - 1):
        raise ValueError(f"{name}: DDS dimensions must be powers of two")
    EXPORTS.mkdir(parents=True, exist_ok=True)
    image.save(EXPORTS / f"{name}.png")
    raw = encode_dds(image)
    (EXPORTS / f"{name}.dds").write_bytes(raw)
    return raw


def write_texture(name, content):
    (ROOT / "textures" / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")
    return export_texture(name, content)


def package_exports(names, kinds=None, extra=None):
    """Keep every unmodified archive member, including legacy unused payloads."""
    release = json.loads((CONFIG / "release.json").read_text())
    exports = {name: (EXPORTS / f"{name}.dds").read_bytes() for name in names}
    results = []
    for kind, filename in release["modules"].items():
        if kinds is not None and kind not in kinds:
            continue
        seed = ROOT / "mods" / filename
        changes = {}
        with zipfile.ZipFile(seed) as archive:
            for member in archive.namelist():
                first, _, rest = member.partition("/")
                virtual = rest if first == "base" or first.startswith("dlc_") else member
                if virtual.startswith("gtsr_solar/") and virtual.endswith(".dds"):
                    name = virtual.removeprefix("gtsr_solar/").removesuffix(".dds")
                    if name in exports:
                        changes[member] = exports[name]
        target = ROOT / "rebuilt/mods" / filename
        update_archive(seed, target, changes, (extra or {}).get(kind, {}))
        results.append(target)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--texture", action="append", help="Active texture basename; repeat to select several")
    parser.add_argument("--exports-only", action="store_true")
    args = parser.parse_args()
    available = {item["name"] for item in json.loads((CONFIG / "textures.json").read_text())}
    names = set(args.texture or available)
    if names - available:
        parser.error("Unknown textures: " + ", ".join(sorted(names - available)))
    for name in sorted(names):
        export_texture(name)
        print("Exported", name, flush=True)
    if not args.exports_only:
        for path in package_exports(names):
            print("Rebuilt", path)
