"""Command line entry point; Blender-only modules stay in Blender subprocesses."""

from __future__ import annotations
from collections.abc import Sequence, Callable
from typing import cast
import argparse
import importlib
import sys

COMMANDS = {
    "build": ("build", "Export SVGs and rebuild module copies under rebuilt/"),
    "fleet": ("liveries.fleet", "Author or calibrate the remaining truck fleet"),
    "fh6": ("liveries.fh6", "Author the FH6 Aero XL Van Leer livery"),
    "coaches": (
        "liveries.coaches",
        "Author coach logos and the Volvo SR4 illustration",
    ),
    "prepare-models": (
        "blender.prepare",
        "Convert private installed models for inspection",
    ),
    "render": ("blender.run", "Create Blender scenes and livery renders"),
    "gallery": ("blender.report", "Create a gallery from Blender inspection reports"),
    "fleet-gallery": ("blender.fleet_report", "Create the four-view truck gallery"),
    "check-scenes": ("blender.check", "Verify saved scenes in a Blender subprocess"),
    "validate-fleet": (
        "validation.fleet",
        "Check routing, payloads, and optional renders",
    ),
    "validate-release": ("validation.release", "Verify the approved release payloads"),
    "audit": (
        "validation.repository",
        "Check active sources, dependencies, and checksums",
    ),
}


def main(argv: Sequence[str] | None = None) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=COMMANDS,
        help="; ".join((f"{k}: {v[1]}" for k, v in COMMANDS.items())),
    )
    if not arguments or arguments[0] in {"-h", "--help"}:
        parser.print_help()
        return
    command = parser.parse_args(arguments[:1]).command
    previous = sys.argv
    try:
        sys.argv = [f"solar-circuit {command}", *arguments[1:]]
        cast(
            Callable[[], None],
            importlib.import_module("solar_circuit." + COMMANDS[command][0]).main,
        )()
    finally:
        sys.argv = previous
