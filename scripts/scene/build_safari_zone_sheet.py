#!/usr/bin/env python3
"""Build a 2x NEAREST key-state sheet for the safari_zone bot scene.

Usage:
    python scripts/scene/build_safari_zone_sheet.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/safari_zone/<run> \
        --out images/POKEMON_RUBY_AXVJ00/safari_zone_20261222.png

Rows (top -> bottom): key states listed in FRAMES; columns: origin / translated.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

FRAMES = (
    ("002.png", "sv_counter"),
    ("007.png", "sv_safari_in"),
    ("009.png", "sv_grass_in"),
    ("020.png", "sv_action_menu"),
    ("048.png", "sv_battle_in"),
    ("057.png", "sv_menu_ball"),
    ("058.png", "sv_menu_pokeblock"),
    ("059.png", "sv_menu_run"),
    ("060.png", "sv_menu_go_near"),
    ("061.png", "sv_menu_ball_back"),
    ("098.png", "sv_throw_end"),
)
SCALE = 2
GAP = 8


def main() -> int:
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
