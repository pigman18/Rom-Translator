#!/usr/bin/env python3
"""Build a 2x NEAREST contact strip for the trainer_card bot scene.

Usage:
    python scripts/scene/build_trainer_card_back_sheet.py \
        --frames-dir work/POKEMON_RUBY_AXVJ00/bot/trainer_card/<run>/translated \
        --out images/POKEMON_RUBY_AXVJ00/trainer_card_back_labels_20261221.png

Two key states are included: frame 016 (trainer card front) and frame 027
(trainer card back with all six stat rows).  Each 240x160 frame is scaled 2x
with NEAREST (integer scale, no blur) and separated by an 8px gap.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

FRAMES = ("016.png", "027.png")
SCALE = 2
GAP = 8


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    src = Path(args.frames_dir)
    imgs = [Image.open(src / name).convert("RGB") for name in FRAMES]
    w, h = imgs[0].size
    sw, sh = w * SCALE, h * SCALE
    sheet = Image.new("RGB", (sw * len(imgs) + GAP * (len(imgs) - 1), sh), (0, 0, 0))
    for i, im in enumerate(imgs):
        sheet.paste(im.resize((sw, sh), Image.NEAREST), (i * (sw + GAP), 0))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"saved {out} {sheet.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
