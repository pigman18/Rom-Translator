#!/usr/bin/env python3
"""Build a 2x NEAREST key-state sheet for the master_ball_catch_pc bot scene.

Usage:
    python scripts/scene/build_master_ball_catch_pc_sheet.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/master_ball_catch_pc/our/<run> \
        --out images/POKEMON_RUBY_AXVJ00/master_ball_catch_pc_20261222.png

Rows (top -> bottom): key states listed in FRAMES; columns: origin / translated.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

FRAMES = (
    ("001.png", "mb_start"),
    ("012.png", "mb_party_last"),
    ("013.png", "mb_action_menu"),
    ("080.png", "mb_menu"),
    ("090.png", "mb_bag"),
    ("099.png", "mb_bag_close"),
    ("100.png", "mb_bag_top"),
    ("107.png", "mb_balls"),
    ("116.png", "mb_master_use"),
    ("215.png", "mb_throw_prompt"),
    ("427.png", "mb_caught"),
    ("438.png", "mb_nick"),
    ("447.png", "mb_sent_pc_typing"),
    ("455.png", "mb_sent_pc"),
)
SCALE = 2
GAP = 8


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="run directory with origin/ and translated/")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    run = Path(args.run)
    od = run / "origin"
    td = run / "translated"
    w, h = 240 * SCALE, 160 * SCALE
    sheet = Image.new(
        "RGB",
        (w * 2 + GAP, h * len(FRAMES) + GAP * (len(FRAMES) - 1)),
        (0, 0, 0),
    )
    for row, (name, _step) in enumerate(FRAMES):
        y = row * (h + GAP)
        for col, d in enumerate((od, td)):
            im = Image.open(d / name).convert("RGB")
            im = im.resize((w, h), Image.NEAREST)
            sheet.paste(im, (col * (w + GAP), y))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"saved {out} {sheet.size} rows={len(FRAMES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
