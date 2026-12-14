#!/usr/bin/env python3
"""Render 4bpp OBJ tile buffers dumped by bot scene probes into PNGs.

Read-only evidence helper for Trade Center homepage OAM mapping.

Usage (from repo root):
    python scripts/link/render_probe_buffers.py \
        work/_link_trade/translated/scene.log --tag home_oam_bufs \
        --base 0x0201D000 --count 13 --out work/_link_trade/_oam_bufs

Each 256-byte buffer is one 32x16 sprite (8x8 tiles, 4bpp).
Nonzero palette index -> white, zero -> black, so the copied glyphs
are readable without knowing the sprite palette.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from PIL import Image

PROBE_RE = re.compile(r"\[PROBE\].*?tag=(\S+).*?addr=0x([0-9A-Fa-f]+).*?hex=([0-9A-Fa-f]+)")


def decode_4bpp(data: bytes, width: int) -> Image.Image:
    height = len(data) * 2 // width
    image = Image.new("L", (width, height), 0)
    px = image.load()
    for ty in range(0, height, 8):
        for tx in range(0, width, 8):
            base = ((ty // 8) * (width // 8) + (tx // 8)) * 32
            for y in range(8):
                for x in range(0, 8, 2):
                    byte = data[base + y * 4 + x // 2]
                    px[tx + x, ty + y] = 255 if (byte & 0x0F) else 0
                    px[tx + x + 1, ty + y] = 255 if (byte >> 4) else 0
    return image


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_log", type=Path)
    ap.add_argument("--tag", help="exact probe tag")
    ap.add_argument("--tag-prefix", help="merge every probe whose tag starts with this")
    ap.add_argument("--base", type=lambda s: int(s, 0), required=True)
    ap.add_argument("--count", type=int, default=13)
    ap.add_argument("--size", type=int, default=0x100)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    if not args.tag and not args.tag_prefix:
        raise SystemExit("pass --tag or --tag-prefix")

    chunks = []
    for line in args.scene_log.read_text(encoding="utf-8", errors="replace").splitlines():
        m = PROBE_RE.search(line)
        if not m:
            continue
        tag = m.group(1)
        if args.tag and tag != args.tag:
            continue
        if args.tag_prefix and not tag.startswith(args.tag_prefix):
            continue
        chunks.append((int(m.group(2), 16), bytes.fromhex(m.group(3))))
    if not chunks:
        raise SystemExit(f"tag {args.tag or args.tag_prefix!r} not found in {args.scene_log}")

    chunks.sort()
    addr = chunks[0][0]
    end = max(a + len(d) for a, d in chunks)
    data = bytearray(end - addr)
    filled = bytearray(len(data))
    for a, d in chunks:
        data[a - addr:a - addr + len(d)] = d
        filled[a - addr:a - addr + len(d)] = b"\x01" * len(d)
    if 0 in filled:
        raise SystemExit("probe chunks leave a gap in the requested range")

    off = args.base - addr
    if off < 0 or off + args.count * args.size > len(data):
        raise SystemExit(
            f"dump addr=0x{addr:X} len={len(data)} does not cover "
            f"0x{args.base:X}+{args.count}*0x{args.size:X}")

    args.out.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("L", (32 * args.count, 16), 0)
    for i in range(args.count):
        chunk = data[off + i * args.size: off + (i + 1) * args.size]
        img = decode_4bpp(chunk, 32)
        img.save(args.out / f"buf_{i:02d}.png")
        sheet.paste(img, (i * 32, 0))
    sheet = sheet.resize((sheet.width * 4, sheet.height * 4), Image.Resampling.NEAREST)
    sheet.save(args.out / "sheet.png")
    print(f"{len(chunks)} probe chunk(s); rendered {args.count} buffers -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
