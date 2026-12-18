#!/usr/bin/env python3
"""从 nav_trainer_eye_all 最新采集结果生成训练家之眼说明图（2x NEAREST，左原版右汉化）。

用法：
    python scripts/scene/build_trainer_eye_sheet.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/nav_trainer_eye_all/<timestamp> \
        --out images/POKEMON_RUBY_AXVJ00/trainer_eye_all_<date>.png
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
    ("te_list_00", "列表首页（奇数词：精英训练家/大小姐/吉他手）"),
    ("te_list_08", "列表翻页（第 2 页）"),
    ("te_list_16", "列表翻页（第 3 页）"),
    ("te_list_40", "列表末页（四天王与冠军）"),
    ("te_detail_00", "详情：泳圈男孩 勇太"),
    ("te_detail_03", "详情：大小姐 蕾香"),
    ("te_detail_34", "详情：道馆馆主 小枫与小南"),
    ("te_detail_40", "详情：冠军 大吾"),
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
            draw.text((x, y), f"{side_label}｜{desc}", fill=(255, 230, 120), font=font)
            im = Image.open(run / side / f"{num:03d}.png").convert("RGB")
            if im.size != (FRAME_W, FRAME_H):
                raise SystemExit(f"{side}/{num:03d}.png 尺寸异常: {im.size}")
            im = im.resize((fw, fh), Image.NEAREST)
            canvas.paste(im, (x, y + LABEL_H))
        y += LABEL_H + fh + GAP

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print(f"{out} {canvas.width}x{canvas.height}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
