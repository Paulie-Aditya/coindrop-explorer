"""
Resize coin icons in place to at most MAX_SIZE px, keeping each file's name and
format so coins.py doesn't change. They display at 18x18 here, but the
Android app shows new coins' icons at up to 48, so 144 covers 3x screens; icons copied from coindrop-web are far bigger, so run this on new ones.

Usage (Pillow is only needed here, so it's not in requirements.txt):
    python3 scripts/shrink_icons.py static/coins/foo.png static/coins/bar.webp

Files that wouldn't get smaller, and animated ones, are left as they are.
"""

import io
import sys
from pathlib import Path

from PIL import Image

MAX_SIZE = 144


def shrink(path: Path) -> tuple[int, int]:
    """Returns (bytes before, bytes after)."""
    data = path.read_bytes()
    with Image.open(io.BytesIO(data)) as img:
        fmt = img.format
        if getattr(img, "is_animated", False):
            return len(data), len(data)
        scale = min(1.0, MAX_SIZE / max(img.size))
        size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
        if fmt == "JPEG":
            out = img.convert("RGB").resize(size, Image.LANCZOS)
        else:
            # Premultiplied while resizing, or transparent pixels bleed into the edges.
            out = img.convert("RGBA").convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")

    buf = io.BytesIO()
    if fmt == "PNG":
        out.save(buf, "PNG", optimize=True)
    elif fmt == "WEBP":
        out.save(buf, "WEBP", quality=85, method=6)
    else:
        out.save(buf, "JPEG", quality=85, optimize=True)

    if buf.tell() >= len(data):
        return len(data), len(data)
    path.write_bytes(buf.getvalue())
    return len(data), buf.tell()


def main(paths: list[str]) -> None:
    total_before = total_after = 0
    for p in paths:
        before, after = shrink(Path(p))
        total_before += before
        total_after += after
    print(f"{len(paths)} files: {total_before:,} -> {total_after:,} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
