#!/usr/bin/env python3
"""Build a 2x NEAREST sheet for the contest_multichoice bot scene.

Usage:
    python scripts/scene/build_contest_multichoice_sheet.py \
        --frames-dir work/POKEMON_RUBY_AXVJ00/bot/contest_multichoice/<run>/translated \
        --out images/POKEMON_RUBY_AXVJ00/contest_multichoice_20261221.png

Key states (top multichoice window region y=0..103):
  018.png main menu (进入/信息/取消)
  028.png info submenu (何为华丽大赛？/华丽大赛类别/级别/取消)
  031.png info submenu cursor on 取消
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

FRAMES = ("018.png", "028.png", "031.png")
CROP = (0, 0, 240, 104)
SCALE = 2
GAP = 8


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    src = Path(args.frames_dir)
    tiles = []
    for name in FRAMES:
        im = Image.open(src / name).convert("RGB").crop(CROP)
        tiles.append(im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST))
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * len(tiles) + GAP * (len(tiles) - 1), h), (0, 0, 0))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * (w + GAP), 0))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"saved {out} {sheet.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
