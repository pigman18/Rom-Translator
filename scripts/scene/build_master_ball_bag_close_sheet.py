#!/usr/bin/env python3
"""战斗背包「关闭背包」说明四版本对照图（2x NEAREST，整帧不裁剪）。

列：原始日版 / 我方 Ruby / 美版汉化 Ruby / 我方 Sapphire。
行：战斗背包滚到最底「关闭背包」帧（master_ball_catch_pc 帧 099）。

用法：
    python scripts/scene/build_master_ball_bag_close_sheet.py \
        --ruby-run work/POKEMON_RUBY_AXVJ00/bot/master_ball_catch_pc/bagfix/<run> \
        --us-run work/POKEMON_RUBY_AXVJ00/bot/master_ball_catch_pc/us_bagfix/<run> \
        --sapp-run work/POKEMON_SAPP_AXPJ00/bot/master_ball_catch_pc/bagfix/<run> \
        --out images/POKEMON_RUBY_AXVJ00/master_ball_bag_close_20261222.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SCALE = 2
GAP = 8
LABEL_H = 24
FONT_SIZE = 16


def get_font(size: int):
    for cand in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                continue
    return ImageFont.load_default()


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--ruby-run", required=True)
    ap.add_argument("--us-run", required=True)
    ap.add_argument("--sapp-run", required=True)
    ap.add_argument("--ruby-frame", default="099")
    ap.add_argument("--us-frame", default="099")
    ap.add_argument("--sapp-frame", default="099")
    ap.add_argument("--out", type=Path,
                    default=ROOT / "images/POKEMON_RUBY_AXVJ00/master_ball_bag_close_20261222.png")
    args = ap.parse_args()

    cols = (
        ("原始日版 Ruby", Path(args.ruby_run) / "origin" / f"{int(args.ruby_frame):03d}.png"),
        ("我方 Ruby", Path(args.ruby_run) / "translated" / f"{int(args.ruby_frame):03d}.png"),
        ("美版汉化 Ruby", Path(args.us_run) / "translated" / f"{int(args.us_frame):03d}.png"),
        ("我方 Sapphire", Path(args.sapp_run) / "translated" / f"{int(args.sapp_frame):03d}.png"),
    )
    w, h = 240 * SCALE, 160 * SCALE
    font = get_font(FONT_SIZE)
    canvas = Image.new(
        "RGB",
        (len(cols) * w + (len(cols) - 1) * GAP, h + LABEL_H),
        (24, 24, 24),
    )
    draw = ImageDraw.Draw(canvas)
    for i, (label, path) in enumerate(cols):
        x = i * (w + GAP)
        draw.text((x + 4, 3), label, fill=(255, 230, 120), font=font)
        im = Image.open(path).convert("RGB").resize((w, h), Image.NEAREST)
        canvas.paste(im, (x, LABEL_H))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.out)
    print(f"saved {args.out} {canvas.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
