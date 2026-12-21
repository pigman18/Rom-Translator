#!/usr/bin/env python3
"""从 intro_story_to_truck 采集生成说明图（2x NEAREST，左原版右汉化）。

注意：两版对白分页数不同（汉化译文更短，台词页数少），同号帧并不对应同一句台词。
本图按「剧情节点」人工对齐原版与汉化的帧号，每行一个节点。

用法：
    python scripts/scene/build_intro_story_pair_sheet.py \
        --run work/POKEMON_SAPP_AXPJ00/bot/intro_story_to_truck/<timestamp> \
        --out images/POKEMON_SAPP_AXPJ00/intro_story_to_truck_20261221.png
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

# (节点说明, 原版帧号, 汉化帧号)；帧号为 manifest number（001 起）
# 对齐依据：同一句台词在两版中的实际显示帧（两版对白分页数不同）。
SHOTS = [
    ("标题画面", 1, 1),
    ("主菜单（新游戏 / 设置）", 2, 2),
    ("开场问候：你好！让你久等了！", 6, 6),
    ("欢迎来到宝可梦的世界", 7, 7),
    ("自我介绍：我的名字叫小田卷", 8, 8),
    ("被称为宝可梦博士", 9, 9),
    ("“宝可梦”的含义", 10, 10),
    ("世界各地都有宝可梦", 11, 11),
    ("人类与宝可梦共同生活（亲密玩伴）", 13, 12),
    ("宝可梦身上隐藏着许多秘密", 18, 16),
    ("为了揭开未解之谜，投身研究", 19, 17),
    ("性别选择", 22, 19),
    ("姓名列表", 23, 20),
    ("命名键盘", 29, 26),
    ("取名后对白：原来是这样", 31, 28),
    ("即将搬到未白镇", 33, 29),
    ("好了，你准备好了吗？", 35, 30),
    ("属于自己的冒险即将拉开序幕", 36, 31),
    ("拿出勇气，投身宝可梦的世界", 37, 32),
    ("有梦想、冒险和友谊在等待着你", 38, 33),
    ("那么，我在宝可梦研究所等着你过来", 39, 34),
    ("进入搬家卡车内部", 42, 37),
    ("纸箱上印着宝可梦的 LOGO", 47, 42),
    ("这是宝可梦牌物流服务", 48, 43),
    ("卡车内部（关闭对白后）", 59, 59),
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
    by_num = {int(p["number"]): p for p in manifest["pairs"]}

    fw, fh = FRAME_W * SCALE, FRAME_H * SCALE
    width = MARGIN * 2 + fw * 2 + MARGIN
    height = MARGIN + len(SHOTS) * (LABEL_H + fh + GAP)
    canvas = Image.new("RGB", (width, height), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)
    font = get_font(16)

    y = MARGIN
    for desc, o_num, t_num in SHOTS:
        for col, (side, side_label, num) in enumerate(
                (("origin", "原版", o_num), ("translated", "汉化", t_num))):
            if num not in by_num:
                raise SystemExit(f"manifest 缺少帧号: {num}")
            x = MARGIN + col * (fw + MARGIN)
            draw.text((x, y), f"{side_label}｜{num:03d} {desc}",
                      fill=(255, 230, 120), font=font)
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
