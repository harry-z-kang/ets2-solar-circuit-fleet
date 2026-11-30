"""Encode opaque BC3 DDS textures with complete mip chains."""

from __future__ import annotations
import io, struct
from PIL import Image


def encode_dds(im: Image.Image) -> bytes:
    im = im.convert("RGBA")
    im.putalpha(255)
    width, height = im.size
    parts: list[bytes] = []
    while True:
        stream = io.BytesIO()
        im.save(stream, format="DDS", pixel_format="DXT5")
        raw = stream.getvalue()
        parts.append(raw[128:])
        if im.size == (1, 1):
            break
        im = im.resize(
            (max(1, im.width // 2), max(1, im.height // 2)), Image.Resampling.LANCZOS
        )
    header = bytearray(raw[:128])
    struct.pack_into("<I", header, 8, 0xA1007)
    struct.pack_into("<II", header, 12, height, width)
    struct.pack_into("<I", header, 20, (width + 3) // 4 * ((height + 3) // 4) * 16)
    struct.pack_into("<I", header, 28, len(parts))
    struct.pack_into("<I", header, 108, 0x401008)
    return bytes(header) + b"".join(parts)
