"""Verify that release promotion changes module metadata only."""

from __future__ import annotations
from ..models import ReleaseValidationReport
from ..models import Release, ReleaseBaseline, FH6Layout, Check
from ..jsonio import load_json
from ..paths import ROOT, CONFIG, REPORTS
import argparse, hashlib, json, zipfile


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    REPORTS.mkdir(exist_ok=True)
    release = load_json(CONFIG / "release.json", Release)
    version = release["version"]
    baseline = load_json(
        CONFIG / "baselines" / f"release-{version}.json", ReleaseBaseline
    )
    checks: list[Check] = []

    def check(name: str, ok: bool) -> None:
        checks.append({"check": name, "passed": bool(ok)})

    check(
        "Only current module filenames",
        {p.name for p in (ROOT / "mods").glob("*.scs")}
        == set(release["modules"].values()),
    )
    for record in baseline["modules"]:
        with zipfile.ZipFile(ROOT / "mods" / record["current"]) as z:
            check("Archive integrity " + record["current"], z.testzip() is None)
            check(
                "Manifest version " + record["current"],
                'package_version: "' + version + '"' in z.read("manifest.sii").decode(),
            )
            check(
                "Payload inventory " + record["current"],
                set(z.namelist()) - {"manifest.sii", "Description.txt"}
                == set(record["preserved_payloads"]),
            )
            for n, h in record["preserved_payloads"].items():
                check(
                    "Preserved " + record["current"] + " " + n,
                    hashlib.sha256(z.read(n)).hexdigest() == h,
                )
    layout = load_json(CONFIG / "liveries/fh6.json", FH6Layout)
    check(
        "Active Blender/FH6 module paths",
        layout["version"] == version
        and layout["truck_module"] == release["modules"]["trucks"]
        and (layout["coach_module"] == release["modules"]["coaches"]),
    )
    report: ReleaseValidationReport = {
        "version": version,
        "source_commit": baseline["source_commit"],
        "checks_passed": sum((c["passed"] for c in checks)),
        "checks_total": len(checks),
        "failures": [c for c in checks if not c["passed"]],
        "checks": checks,
    }
    (REPORTS / "release-validation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "checks"}, indent=2))
    assert not report["failures"]


if __name__ == "__main__":
    main()
