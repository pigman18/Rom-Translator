#!/usr/bin/env python3
"""从 naming_keyboard 采集生成说明图（2x NEAREST，左原版右汉化）。

用法：
    python scripts/scene/build_naming_keyboard_sheet.py \
        --run work/POKEMON_SAPP_AXPJ00/bot/naming_keyboard/<timestamp> \
        --out images/POKEMON_SAPP_AXPJ00/naming_keyboard_20261221.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]

# (场景步骤名, 中文说明)
SHOTS = [
    ("p2_keyboard_1", "初始布局（原版片假名 / 汉化平假名）"),
    ("p3_keyboard_2", "切页 1（原版平假名 / 汉化 ABC）"),
    ("p4_keyboard_3", "切页 2（原版 ABC / 汉化片假名）"),
    ("p6_sel_kana", "功能列选中：顶栏切换按钮"),
    ("p7_sel_kana_page", "功能列 SELECT 切页"),
    ("p8_sel_modoru", "功能列选中：「回退」按钮"),
    ("p9_sel_owaru", "功能列选中：「確定」按钮"),
]

SCALE = 2
FRAME_W, FRAME_H = 240, 160
MARGIN = 12
GAP = 10
LABEL_H = 24


def get_font(size: int):
    for p in FONT_CANDIDATES:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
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
    ap.add_argument("--run", required=True, help="bot 采集时间戳目录")
    ap.add_argument("--out", required=True, help="输出 PNG")
    args = ap.parse_args()

    run = Path(args.run)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    pairs = {p["scene_step"]: p for p in manifest["pairs"]}

    fw, fh = FRAME_W * SCALE, FRAME_H * SCALE
    width = MARGIN * 2 + fw * 2 + MARGIN
    height = MARGIN + len(SHOTS) * (LABEL_H + fh + GAP)
    canvas = Image.new("RGB", (width, height), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)
    font = get_font(16)

    y = MARGIN
    for step, desc in SHOTS:
        if step not in pairs:
            raise SystemExit(f"manifest 缺少场景步骤: {step}")
        num = pairs[step]["number"]
        for col, (side, side_label) in enumerate((("origin", "原版"), ("translated", "汉化"))):
            x = MARGIN + col * (fw + MARGIN)
            draw.text((x, y), f"{side_label}｜{num:03d} {desc}", fill=(255, 230, 120), font=font)
            im = Image.open(run / side / f"{num:03d}.png").convert("RGB")
            if im.size != (FRAME_W, FRAME_H):
                raise SystemExit(f"{side}/{num:03d}.png 尺寸异常: {im.size}")
            canvas.paste(im.resize((fw, fh), Image.NEAREST), (x, y + LABEL_H))
        y += LABEL_H + fh + GAP

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print(f"{out} {canvas.width}x{canvas.height}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
