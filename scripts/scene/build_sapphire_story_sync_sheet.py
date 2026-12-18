#!/usr/bin/env python3
"""蓝宝石剧情文本全量同步验收说明图（2x NEAREST，origin|translated 对照）。

读取 story_sync_pc_warp.sav 下 story_sync_mauville_boy 最新采集帧（紫堇市男孩
对话 2 页），输出 images/POKEMON_SAPP_AXPJ00/story_sync_mauville_boy_20261219.png。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/POKEMON_SAPP_AXPJ00/bot/story_sync_mauville_boy"
OUT = ROOT / "images/POKEMON_SAPP_AXPJ00/story_sync_mauville_boy_20261219.png"

ROWS = [
    (22, "第1页：宝可梦对战与恢复健康"),
    (27, "第2页：受伤后要温柔治疗"),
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
    run = sorted((p for p in BASE.iterdir() if p.is_dir()), key=lambda p: p.name)[-1]
    for r, (seq, label) in enumerate(ROWS):
        base_y = 10 + r * row_h
        for c, (side, prefix) in enumerate((("origin", "原版"), ("translated", "汉化"))):
            x = 8 + c * 488
            d.text((x, base_y), f"{prefix}-{label}", fill=(255, 230, 120), font=font)
            im = Image.open(run / side / f"{seq:03d}.png").convert("RGB")
            canvas.paste(im.resize((cell_w, cell_h), Image.NEAREST), (x, base_y + 16))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(f"-> {OUT} ({width}x{canvas.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
