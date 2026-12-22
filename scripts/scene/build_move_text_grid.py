#!/usr/bin/env python3
"""把 move_use_texts 采集帧的文本框区域裁出来排成审核联系表。

用法:
  python scripts/scene/build_move_text_grid.py \
      --run work/.../move_use_texts/our/<stamp> --side translated \
      --out-dir work/_move_runs/audit --pattern '^m\\d{3}_01$'

每个格子保留原尺寸（scale 只能整数倍 NEAREST），上方标 tag，便于逐张看图。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GAP = 4
LABEL_H = 13


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--side", choices=["origin", "translated"], default="translated")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--pattern", default=r"^m\d{3}_\d{2}$")
    ap.add_argument("--crop", default="0,96,240,64")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--rows", type=int, default=10)
    ap.add_argument("--scale", type=int, default=1)
    args = ap.parse_args()

    run = Path(args.run)
    side_dir = run / args.side
    tags = []
    rx = re.compile(args.pattern)
    for line in (side_dir / "index.csv").read_text(encoding="utf-8", errors="replace").splitlines():
        p = line.split(",")
        if len(p) >= 4 and rx.search(p[2].strip()):
            tags.append((p[2].strip(), p[3].strip()))
    if not tags:
        raise SystemExit("没有匹配的帧")
    cx, cy, cw, ch = [int(v) for v in args.crop.split(",")]
    cw *= args.scale
    ch *= args.scale
    cell_w = cw
    cell_h = ch + LABEL_H
    per = args.cols * args.rows
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 11)
    except Exception:
        font = ImageFont.load_default()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for si in range(0, len(tags), per):
        chunk = tags[si:si + per]
        rows = (len(chunk) + args.cols - 1) // args.cols
        sheet = Image.new("RGB", (args.cols * cell_w + (args.cols - 1) * GAP,
                                  rows * cell_h + (rows - 1) * GAP), (16, 16, 16))
        draw = ImageDraw.Draw(sheet)
        for idx, (tag, png) in enumerate(chunk):
            r, c = divmod(idx, args.cols)
            x = c * (cell_w + GAP)
            y = r * (cell_h + GAP)
            draw.text((x + 2, y), tag, fill=(230, 230, 120), font=font)
            im = Image.open(side_dir / png).convert("RGB").crop((cx, cy, cx + cw // args.scale, cy + ch // args.scale))
            if args.scale != 1:
                im = im.resize((cw, ch), Image.NEAREST)
            sheet.paste(im, (x, y + LABEL_H))
        out = out_dir / f"{args.side}_grid_{si // per + 1:02d}.png"
        sheet.save(out)
        print(f"{out} {sheet.size} frames={len(chunk)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
