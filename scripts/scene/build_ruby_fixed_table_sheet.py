#!/usr/bin/env python3
"""红宝石固定表译文同步验收说明图（2x NEAREST，origin|translated 对照）。

读取本次最新采集的 bag_pockets / dex / pokemon_menu / navigator 场景帧，
输出 images/POKEMON_RUBY_AXVJ00/fixed_tables_rsc_20261218.png。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/POKEMON_RUBY_AXVJ00/bot"
OUT = ROOT / "images/POKEMON_RUBY_AXVJ00/fixed_tables_rsc_20261218.png"

ROWS = [
    ("bag_pockets", "20261218T212912_085743", 10, "背包精灵球口袋"),
    ("dex", "20261218T212925_722689", 157, "图鉴条目页"),
    ("pokemon_menu", "20261218T212947_230937", 49, "队伍动作菜单"),
    ("navigator", "20261218T213004_267811", 100, "训练家之眼列表"),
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
    for r, (scene, ts, seq, label) in enumerate(ROWS):
        base_y = 10 + r * row_h
        for c, (side, prefix) in enumerate((("origin", "原版"), ("translated", "汉化"))):
            x = 8 + c * 488
            d.text((x, base_y), f"{prefix}-{label}", fill=(255, 230, 120), font=font)
            p = BASE / scene / ts / side / f"{seq:03d}.png"
            im = Image.open(p).convert("RGB")
            if im.size != (240, 160):
                im = im.resize((240, 160), Image.NEAREST)
            canvas.paste(im.resize((cell_w, cell_h), Image.NEAREST), (x, base_y + 16))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(f"-> {OUT} ({width}x{canvas.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
