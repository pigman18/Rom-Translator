#!/usr/bin/env python3
"""Build key-state / 3-version sheets for the move_use_texts bot scene.

用法:
  # 原版 vs 我方（2 列）
  python scripts/scene/build_move_use_texts_sheet.py \
      --run-our work/.../move_use_texts/our/<stamp> \
      --out images/POKEMON_RUBY_AXVJ00/move_use_texts_20261222.png

  # 原版 vs 我方 vs 美版汉化（3 列）
  python scripts/scene/build_move_use_texts_sheet.py \
      --run-our work/.../move_use_texts/our/<stamp> \
      --run-us  work/.../move_use_texts/us/<stamp> \
      --tags m001_01,m019_03,m144_02 \
      --out images/POKEMON_RUBY_AXVJ00/move_use_texts_3ver_20261222.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

SCALE = 2
GAP = 8

DEFAULT_TAGS = (
    "b1_party_01",
    "b1_menu",
    "m001_01",
    "m019_01",
    "m019_04",
    "m120_02",
    "m130_02",
    "m144_02",
    "m193_02",
    "m195_02",
    "m264_04",
    "m340_01",
)

DIFF_TAGS = (
    "m001_01",
    "m019_03",
    "m130_02",
    "m144_02",
    "m195_02",
    "m253_02",
    "m264_04",
    "m340_01",
)


def tag_map(side_dir: Path) -> dict[str, str]:
    out = {}
    idx = side_dir / "index.csv"
    for line in idx.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split(",")
        if len(parts) >= 4:
            out[parts[2].strip()] = parts[3].strip()
    return out


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-our", required=True)
    ap.add_argument("--run-us", default=None)
    ap.add_argument("--tags", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    our = Path(args.run_our)
    us = Path(args.run_us) if args.run_us else None
    tags = [t.strip() for t in args.tags.split(",")] if args.tags else (
        DIFF_TAGS if us else DEFAULT_TAGS)

    cols = [("origin", our / "origin"), ("our", our / "translated")]
    if us:
        cols.append(("us", us / "translated"))
    maps = {name: tag_map(d) for name, d in cols}

    w, h = 240 * SCALE, 160 * SCALE
    sheet = Image.new(
        "RGB",
        (w * len(cols) + GAP * (len(cols) - 1),
         h * len(tags) + GAP * (len(tags) - 1)),
        (0, 0, 0),
    )
    for row, tag in enumerate(tags):
        y = row * (h + GAP)
        for col, (name, d) in enumerate(cols):
            png = maps[name].get(tag)
            if not png:
                raise SystemExit(f"{name} 缺少标签 {tag}")
            im = Image.open(d / png).convert("RGB")
            im = im.resize((w, h), Image.NEAREST)
            sheet.paste(im, (col * (w + GAP), y))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"saved {out} {sheet.size} tags={len(tags)} cols={len(cols)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
