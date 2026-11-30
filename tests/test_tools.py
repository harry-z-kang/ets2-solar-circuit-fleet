"""Regression checks for the shared build pipeline and command boundaries."""

import contextlib
import io
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile
from PIL import Image
from solar_circuit.models import Vehicle
from solar_circuit.archives import update_archive
from solar_circuit.cli import COMMANDS, main
from solar_circuit.dds import encode_dds
from solar_circuit.paint import assignments, accessory_text
from solar_circuit.blender.run import required_textures


class ToolsTest(unittest.TestCase):
    def test_render_cache_uses_selected_parts_in_both_config_formats(self) -> None:
        config: dict[str, Vehicle] = {
            "focus": {
                "main": "focus.pim",
                "parts": [
                    {"model": "focus.pim", "texture": "body"},
                    {"model": "mirror.pim", "texture": "mirror"},
                    {"model": "unpainted.pim"},
                ],
            },
            "fleet": {
                "main": "fleet.pim",
                "texture": "cab",
                "parts": [
                    {"model": "side.pim", "texture": "side"},
                    {"model": "unpainted.pim"},
                ],
            },
            "unselected": {
                "main": "other.pim",
                "parts": [{"model": "other.pim", "texture": "unused"}],
            },
        }
        self.assertEqual(required_textures(config, ["focus"]), {"body", "mirror"})
        self.assertEqual(
            required_textures(config, ["focus", "fleet"]),
            {"body", "mirror", "cab", "side"},
        )

    def test_bc3_mips_and_opaque_paint(self) -> None:
        raw = encode_dds(Image.new("RGBA", (8, 4), (5, 30, 57, 0)))
        self.assertEqual(raw[:4], b"DDS ")
        self.assertEqual(raw[84:88], b"DXT5")
        self.assertEqual(struct.unpack_from("<II", raw, 12), (4, 8))
        self.assertEqual(struct.unpack_from("<I", raw, 28)[0], 4)
        self.assertEqual(len(raw), 128 + 32 + 16 + 16 + 16)
        self.assertEqual(
            Image.open(io.BytesIO(raw)).convert("RGBA").getchannel("A").getextrema(),
            (255, 255),
        )

    def test_archive_update_preserves_unrelated_members_and_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            seed = Path(folder) / "seed.scs"
            target = Path(folder) / "new/copy.scs"
            before = {
                "manifest.sii": b'package_version: "0.5.4"',
                "Description.txt": b"Approved description",
                "paint.dds": b"old",
                "unrelated.bin": bytes(range(256)),
                "unused.dds": b"retained legacy",
            }
            with zipfile.ZipFile(seed, "w") as z:
                for name, raw in before.items():
                    z.writestr(name, raw)
            update_archive(seed, target, {"paint.dds": b"new"}, {"route.sii": b"added"})
            with zipfile.ZipFile(target) as z:
                self.assertEqual(set(z.namelist()), set(before) | {"route.sii"})
                for name, raw in before.items():
                    self.assertEqual(
                        z.read(name), b"new" if name == "paint.dds" else raw
                    )
                self.assertEqual(z.read("route.sii"), b"added")
            self.assertEqual(seed.read_bytes()[:2], b"PK")

    def test_accessory_routing_roundtrip(self) -> None:
        mapping = {
            "f_bumper.paint": "fleet-solid-navy",
            "mirror.paint": "fleet-solid-white",
            "mirror.camera": "fleet-solid-white",
        }
        self.assertEqual(assignments(accessory_text(mapping)), mapping)

    def test_every_command_help_runs_without_blender(self) -> None:
        for command in COMMANDS:
            with (
                self.subTest(command=command),
                contextlib.redirect_stdout(io.StringIO()) as output,
            ):
                try:
                    main([command, "--help"])
                except SystemExit as exc:
                    self.assertEqual(exc.code, 0)
                self.assertIn("usage:", output.getvalue())

    def test_build_rejects_unknown_sources_before_writing(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                main(["build", "--texture", "no-such-texture"])
            self.assertEqual(result.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
