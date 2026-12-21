#!/usr/bin/env python3
"""从 dex_search 采集生成说明图（4 列 × 3 行，translated 帧 2x NEAREST）。

布局对齐 Ruby 版 `dex_search_20261220.png`：每格 480×320，上方 34px 标注
「帧号 + 说明」，不缩放非整数倍。

用法：
    python scripts/scene/build_dex_search_sheet.py \
        --run work/POKEMON_SAPP_AXPJ00/bot/dex_search/<timestamp> \
        --out images/POKEMON_SAPP_AXPJ00/dex_search_20261221.png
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

# (场景步骤名, 中文说明)，按 4 列 × 3 行顺序填入
SHOTS = [
    ("dex_open", "图鉴列表"),
    ("search_top", "搜索主界面"),
    ("name_open", "名字选项"),
    ("name_dn09", "名字选项底部"),
    ("color_open", "颜色选项"),
    ("color_dn10", "颜色选项底部"),
    ("type_open", "属性选项"),
    ("type_dn17", "属性选项底部"),
    ("order_open", "顺序选项"),
    ("mode_open", "模式选项"),
    ("search_result", "执行搜索"),
    ("search_results", "搜索结果"),
]

COLS = 4
SCALE = 2
FRAME_W, FRAME_H = 240, 160
CELL_W, CELL_H = FRAME_W * SCALE, FRAME_H * SCALE
LABEL_H = 34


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

    rows = (len(SHOTS) + COLS - 1) // COLS
    width = COLS * CELL_W
    height = rows * (LABEL_H + CELL_H)
    canvas = Image.new("RGB", (width, height), (16, 16, 16))
    draw = ImageDraw.Draw(canvas)
    font = get_font(18)

    for idx, (step, desc) in enumerate(SHOTS):
        if step not in pairs:
            raise SystemExit(f"manifest 缺少场景步骤: {step}")
        num = pairs[step]["number"]
        row, col = divmod(idx, COLS)
        x = col * CELL_W
        y = row * (LABEL_H + CELL_H)
        draw.text((x + 6, y + 5), f"{num:03d} {desc}", fill=(240, 240, 240), font=font)
        im = Image.open(run / "translated" / f"{num:03d}.png").convert("RGB")
        if im.size != (FRAME_W, FRAME_H):
            raise SystemExit(f"translated/{num:03d}.png 尺寸异常: {im.size}")
        canvas.paste(im.resize((CELL_W, CELL_H), Image.NEAREST), (x, y + LABEL_H))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print(f"{out} {canvas.width}x{canvas.height}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
