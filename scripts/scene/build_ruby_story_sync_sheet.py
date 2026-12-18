#!/usr/bin/env python3
"""红宝石剧情文本全量同步验收说明图（2x NEAREST，origin|translated 对照）。

读取 pc_warp.sav 下 story_sync_school 最新采集帧（学校女生 3 页对话），输出
images/POKEMON_RUBY_AXVJ00/story_sync_school_20261219.png。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/POKEMON_RUBY_AXVJ00/bot/story_sync_school"
RUN = "20261219T013038_993741"
OUT = ROOT / "images/POKEMON_RUBY_AXVJ00/story_sync_school_20261219.png"

ROWS = [
    (26, "第1页：招式会让宝可梦混乱"),
    (33, "第2页：混乱时会攻击自己"),
    (40, "第3页：离开对战后恢复"),
]


def get_font(size: int):
    for cand in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
                 r"C:\Windows\Fonts\simsun.ttc"):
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
    bg = (24, 24, 24)
    font = get_font(13)
    cell_w, cell_h, row_h = 480, 320, 346
    width = 984
    canvas = Image.new("RGB", (width, 6 + row_h * len(ROWS)), bg)
    d = ImageDraw.Draw(canvas)
    for r, (seq, label) in enumerate(ROWS):
        base_y = 10 + r * row_h
        for c, (side, prefix) in enumerate((("origin", "原版"), ("translated", "汉化"))):
            x = 8 + c * 488
            d.text((x, base_y), f"{prefix}-{label}", fill=(255, 230, 120), font=font)
            im = Image.open(BASE / RUN / side / f"{seq:03d}.png").convert("RGB")
            canvas.paste(im.resize((cell_w, cell_h), Image.NEAREST), (x, base_y + 16))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(f"-> {OUT} ({width}x{canvas.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
