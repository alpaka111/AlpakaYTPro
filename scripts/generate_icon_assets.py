#!/usr/bin/env python3
import math
import struct
import subprocess
import shutil
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "icons"
ICONSET_DIR = ASSETS_DIR / "AlpakaYTPro.iconset"
BASE_PNG = ASSETS_DIR / "alpaka_1024.png"
ICNS_PATH = ASSETS_DIR / "alpaka.icns"
ICO_PATH = ASSETS_DIR / "alpaka.ico"


def _chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path: Path, width: int, height: int) -> None:
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            nx = x / (width - 1)
            ny = y / (height - 1)

            r = int(20 + 15 * (1 - ny))
            g = int(88 + 75 * nx)
            b = int(120 + 85 * (1 - nx * 0.5))
            a = 255

            cx, cy = 0.5, 0.5
            dx = (nx - cx) * 1.05
            dy = (ny - cy) * 1.05
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0.5:
                fade = max(0.0, min(1.0, (0.6 - dist) / 0.1))
                a = int(255 * fade)

            # "A" logotype shape
            ax1 = abs(nx - 0.5)
            ay = ny
            in_a = ay > 0.2 and ay < 0.84 and ax1 < (0.28 - (ay - 0.2) * 0.33)
            in_hole = ay > 0.48 and ay < 0.68 and ax1 < (0.08 - (ay - 0.48) * 0.12)
            bar = ay > 0.56 and ay < 0.62 and ax1 < 0.16
            if (in_a and not in_hole) or bar:
                r, g, b, a = 245, 248, 252, 255

            row.extend((r, g, b, a))
        rows.append(bytes(row))

    raw = b"".join(rows)
    compressed = zlib.compress(raw, 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack("!2I5B", width, height, 8, 6, 0, 0, 0))
    png += _chunk(b"IDAT", compressed)
    png += _chunk(b"IEND", b"")
    path.write_bytes(png)


def write_ico(path: Path, png_path: Path) -> None:
    png_data = png_path.read_bytes()
    header = struct.pack("<HHH", 0, 1, 1)
    # width=0,height=0 in ICO means 256 for PNG-compressed icon entry
    directory = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png_data), 22)
    path.write_bytes(header + directory + png_data)


def run() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    write_png(BASE_PNG, 1024, 1024)
    write_ico(ICO_PATH, BASE_PNG)

    if shutil.which("sips") and shutil.which("iconutil"):
        ICONSET_DIR.mkdir(parents=True, exist_ok=True)
        sizes = [16, 32, 64, 128, 256, 512, 1024]
        for size in sizes:
            out = ICONSET_DIR / f"icon_{size}x{size}.png"
            subprocess.run(["sips", "-z", str(size), str(size), str(BASE_PNG), "--out", str(out)], check=True, capture_output=True)
            if size in (16, 32, 128, 256, 512):
                out2 = ICONSET_DIR / f"icon_{size}x{size}@2x.png"
                subprocess.run(["sips", "-z", str(size * 2), str(size * 2), str(BASE_PNG), "--out", str(out2)], check=True, capture_output=True)
        subprocess.run(["iconutil", "-c", "icns", str(ICONSET_DIR), "-o", str(ICNS_PATH)], check=True, capture_output=True)
        print(f"Generated: {ICNS_PATH}")
    else:
        print("Skipped ICNS generation (requires macOS tools: sips, iconutil)")

    print(f"Generated: {BASE_PNG}")
    print(f"Generated: {ICO_PATH}")


if __name__ == "__main__":
    run()
