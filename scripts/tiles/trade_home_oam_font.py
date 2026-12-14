#!/usr/bin/env python3
"""Render Trade Center homepage OAM text from the project's pinned 12 px BDF.

The output is palette-indexed 4bpp tile data, not PNG converted back to indexed
pixels.  It replaces only the trade screen's private EWRAM tile buffers; the
shared Japanese ROM font and OBJ palette remain untouched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = ROOT / "scripts" / "tiles"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from PIL import Image  # noqa: E402
from render_squashed_cjk import glyph_mask, parse_bdf  # noqa: E402

FONT = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "fonts" / "normal.bdf"
OUT = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "hook" / "assets"
INK_INDEX = 12  # pal7[12] = white; index 0 remains transparent.


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode_4bpp(image: Image.Image) -> bytes:
    """Encode OBJ tiles: four tiles across the top, then four across the bottom."""
    out = bytearray()
    for ty in range(0, image.height, 8):
        for tx in range(0, image.width, 8):
            for y in range(ty, ty + 8):
                for x in range(tx, tx + 8, 2):
                    lo = image.getpixel((x, y)) & 0x0F
                    hi = image.getpixel((x + 1, y)) & 0x0F
                    out.append(lo | (hi << 4))
    return bytes(out)


def render_text(glyphs, text: str, width: int, *, centered: bool) -> Image.Image:
    image = Image.new("P", (width, 16), 0)
    text_width = len(text) * 12
    if text_width > width:
        raise ValueError(f"{text!r}: {text_width}px exceeds {width}px buffer")
    x0 = (width - text_width) // 2 if centered else 0
    for i, char in enumerate(text):
        mask = glyph_mask(glyphs[ord(char)])
        x = x0 + i * 12 + (12 - mask.width) // 2
        y = 2 + (12 - mask.height) // 2
        image.paste(INK_INDEX, (x, y), mask)
    return image


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-dir", type=Path,
                        help="optional directory for enlarged asset-only previews")
    args = parser.parse_args()

    glyphs = parse_bdf(FONT)
    required = "取消请选择宝可梦祐树"
    missing = sorted(set(required) - {chr(cp) for cp in glyphs})
    if missing:
        raise SystemExit(f"missing glyphs in {FONT}: {missing}")

    images = {
        "trade_cancel.bin": render_text(glyphs, "取消", 32, centered=True),
        "trade_prompt.bin": render_text(glyphs, "请选择宝可梦", 128, centered=False),
        "trade_trainer_yuki.bin": render_text(glyphs, "祐树", 32, centered=True),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, image in images.items():
        raw = encode_4bpp(image)
        expected = image.width * image.height // 2
        if len(raw) != expected:
            raise AssertionError((name, len(raw), expected))
        (OUT / name).write_bytes(raw)
        records[name] = {
            "text": {"trade_cancel.bin": "取消",
                     "trade_prompt.bin": "请选择宝可梦",
                     "trade_trainer_yuki.bin": "祐树"}[name],
            "width": image.width,
            "height": image.height,
            "bpp": 4,
            "ink_index": INK_INDEX,
            "bytes": len(raw),
            "sha256": sha256(raw),
        }

    manifest = {
        "schema": 1,
        "generator": "scripts/tiles/trade_home_oam_font.py",
        "font": str(FONT.relative_to(ROOT)).replace("\\", "/"),
        "font_sha256": sha256(FONT.read_bytes()),
        "tile_order": "8x8 tiles, top row left-to-right, then bottom row",
        "assets": records,
    }
    (OUT / "trade_home_oam_assets.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            rgb = Image.new("RGB", image.size, (0, 0, 0))
            for y in range(image.height):
                for x in range(image.width):
                    if image.getpixel((x, y)):
                        rgb.putpixel((x, y), (255, 255, 255))
            rgb.resize((image.width * 6, image.height * 6), Image.Resampling.NEAREST).save(
                args.preview_dir / name.replace(".bin", ".png"))

    for name, record in records.items():
        print(f"{name}: {record['bytes']}B sha256={record['sha256']} text={record['text']}")


if __name__ == "__main__":
    main()
