"""Audit canonical assets, module dependencies, and public file checksums."""

from __future__ import annotations
from ..models import RepositoryAuditReport
from ..models import Release, Texture, Vehicle, Check
from ..jsonio import load_json
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
from urllib.parse import unquote, urlsplit
import zipfile
from ..paths import ROOT, CONFIG, REPORTS


class Options(argparse.Namespace):
    exports: Path | None
    write_checksums: bool


def public_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    )
    return sorted(
        {
            name
            for name in result.stdout.decode("utf-8").split("\x00")
            if name and name != "SHA256SUMS.json" and (ROOT / name).is_file()
        }
    )


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--exports",
        type=Path,
        help="Verify every active DDS export against its module payload",
    )
    parser.add_argument(
        "--write-checksums",
        action="store_true",
        help="Refresh the public file manifest after intentional edits",
    )
    args = parser.parse_args(namespace=Options())
    release = load_json(CONFIG / "release.json", Release)
    index = load_json(CONFIG / "textures.json", list[Texture])
    checks: list[Check] = []

    def check(name: str, ok: bool) -> None:
        checks.append({"check": name, "passed": bool(ok)})

    active: set[str] = set()
    packaged: dict[str, list[bytes]] = {}
    for filename in release["modules"].values():
        path = ROOT / "mods" / filename
        check(
            "Approved module hash " + filename,
            sha256(path.read_bytes()) == release["module_sha256"][filename],
        )
        with zipfile.ZipFile(path) as archive:
            members = archive.namelist()
            check(
                "Archive integrity " + filename,
                archive.testzip() is None and len(set(members)) == len(members),
            )
            for member in members:
                if member.endswith(".sii"):
                    active.update(
                        re.findall(
                            '/gtsr_solar/([^"\\s]+)\\.tobj',
                            archive.read(member).decode(),
                        )
                    )
                elif member.endswith(".dds"):
                    packaged.setdefault(Path(member).stem, []).append(
                        archive.read(member)
                    )
            # Cross-module availability is checked after all archives are read.
            for name in active:
                for member in (m for m in members if m.endswith("/" + name + ".tobj")):
                    expected = ("/gtsr_solar/" + name + ".dds").encode()
                    check("TOBJ target " + member, expected in archive.read(member))
    names = [item["name"] for item in index]
    sources = {p.stem for p in (ROOT / "textures").glob("*.svg")}
    check("Index has unique texture names", len(names) == len(set(names)))
    check("Index contains exactly referenced textures", set(names) == active)
    check("Canonical sources contain exactly referenced textures", sources == active)
    check(
        "No duplicate PNG/DDS exports in textures",
        all((p.suffix == ".svg" for p in (ROOT / "textures").iterdir())),
    )
    for item in index:
        name = item["name"]
        check("Packaged DDS " + name, name in packaged)
        for raw in packaged.get(name, []):
            check(
                "DDS dimensions " + name,
                list(reversed(struct.unpack_from("<II", raw, 12))) == item["size"],
            )
            check(
                "DDS format/mips " + name,
                raw[84:88] == b"DXT5"
                and struct.unpack_from("<I", raw, 28)[0] == item["mip_levels"],
            )
        if args.exports:
            export = args.exports / (name + ".dds")
            check(
                "Exact exported DDS " + name,
                export.exists()
                and all((export.read_bytes() == raw for raw in packaged.get(name, []))),
            )
    for config_path in (CONFIG / "blender").glob("*.json"):
        for key, vehicle in load_json(config_path, dict[str, Vehicle]).items():
            check(
                "Configured body texture " + key,
                vehicle.get("texture", vehicle["parts"][0].get("texture")) in active,
            )
            for part in vehicle["parts"]:
                if part.get("texture"):
                    check(
                        "Configured part texture " + key + " " + part["model"],
                        part.get("texture") in active,
                    )
    current = {name: sha256((ROOT / name).read_bytes()) for name in public_files()}
    for name in current:
        path = ROOT / name
        if path.suffix.lower() not in {".md", ".html"}:
            continue
        content = path.read_text(encoding="utf-8")
        links: list[str] = (
            re.findall("\\]\\(([^)]+)\\)", content)
            if path.suffix == ".md"
            else re.findall('(?:href|src)="([^"]+)"', content)
        )
        for target in links:
            url = urlsplit(target)
            if url.scheme or url.netloc or (not url.path):
                continue
            check(
                "Local link " + name + " -> " + target,
                (path.parent / unquote(url.path)).exists(),
            )
    check(
        "No redistributed models/scenes",
        not any(
            (
                Path(name).suffix.lower() in {".pim", ".pit", ".pmd", ".pmg", ".blend"}
                for name in current
            )
        ),
    )
    manifest = ROOT / "SHA256SUMS.json"
    if args.write_checksums:
        manifest.write_text(
            json.dumps(current, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    check(
        "Public file checksums and inventory",
        load_json(manifest, dict[str, str]) == current,
    )
    result: RepositoryAuditReport = {
        "version": release["version"],
        "active_textures": len(active),
        "public_files": len(current) + 1,
        "checks_passed": sum((c["passed"] for c in checks)),
        "checks_total": len(checks),
        "failures": [c for c in checks if not c["passed"]],
        "checks": checks,
    }
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "repository-audit.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({k: v for k, v in result.items() if k != "checks"}, indent=2))
    if result["failures"]:
        raise SystemExit(1)
