"""SVG primitives and rendering used by current livery generators."""

from __future__ import annotations
import base64, html, struct
from functools import lru_cache
from PIL import Image
import pymupdf
from .paths import ROOT

NAVY = "#051E39"
GOLD = "#B39051"
WHITE = "#FFFFFF"


@lru_cache(maxsize=1)
def logo_data() -> str:
    return base64.b64encode(
        (ROOT / "artwork/gtsr-logo-original.png").read_bytes()
    ).decode()


def rect(x: float, y: float, w: float, h: float, color: str) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'


def label(x: float, y: float, value: str, size: float = 34, color: str = WHITE) -> str:
    return f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" font-weight="700" fill="{color}">{html.escape(value)}</text>'


def logo(x: float, y: float, w: float) -> str:
    return f'<image x="{x}" y="{y}" width="{w}" height="{w * 186 / 922}" href="data:image/png;base64,{logo_data()}"/>'


def svg(w: float, h: float, s: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{s}</svg>'


def render(s: str) -> Image.Image:
    doc = pymupdf.open(stream=s.encode(), filetype="svg")
    pix = doc[0].get_pixmap(alpha=True)
    im = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
    im.putalpha(255)
    return im


def tobj(path: str) -> bytes:
    head = bytes.fromhex(
        "010AB170000000000000000000000000000000000100020002000303030002020001000000010000"
    )
    b = ("/" + path).encode("ascii")
    return head + struct.pack("<II", len(b), 0) + b
