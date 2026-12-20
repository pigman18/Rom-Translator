#!/usr/bin/env python3
"""Build a 2x NEAREST sheet for the battle_already_out bot scene.

Usage:
    python scripts/scene/build_battle_already_out_sheet.py \
        --origin-dir work/POKEMON_RUBY_AXVJ00/bot/battle_already_out/<run>/origin \
        --translated-dir work/POKEMON_RUBY_AXVJ00/bot/battle_already_out/<run>/translated \
        --out images/POKEMON_RUBY_AXVJ00/battle_already_out_20261221.png

Rows (top -> bottom): frame 032 battle menu, 061 submenu, 062 message first frame,
126 message settled.
Columns (left -> right): origin, translated.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

FRAMES = ("032.png", "061.png", "062.png", "126.png")
SCALE = 2
GAP = 8


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--origin-dir", required=True)
    ap.add_argument("--translated-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    od = Path(args.origin_dir)
    td = Path(args.translated_dir)
    w, h = 240 * SCALE, 160 * SCALE
    sheet = Image.new(
        "RGB",
        (w * 2 + GAP, h * len(FRAMES) + GAP * (len(FRAMES) - 1)),
        (0, 0, 0),
    )
    for row, name in enumerate(FRAMES):
        y = row * (h + GAP)
        for col, d in enumerate((od, td)):
            im = Image.open(d / name).convert("RGB")
            im = im.resize((w, h), Image.NEAREST)
            sheet.paste(im, (col * (w + GAP), y))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"saved {out} {sheet.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
