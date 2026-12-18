#!/usr/bin/env python3
"""用最新一次 bot 采集帧生成蓝宝石场景说明图（images/POKEMON_SAPP_AXPJ00）。

每场景一张 PNG；每行一张 240x160 原帧按 2x NEAREST 放大到 480x320，
左右并排 origin / translated（单边场景只放 translated）。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/POKEMON_SAPP_AXPJ00/bot"
OUT_DIR = ROOT / "images/POKEMON_SAPP_AXPJ00"

# (scene, [[(side, seq, caption), ...], ...])
LAYOUT = {
    "start_menu": [
        [("origin", 4, "原版-开始菜单首页"), ("translated", 4, "汉化-开始菜单首页")],
        [("origin", 51, "原版-开始菜单第8项"), ("translated", 51, "汉化-开始菜单第8项")],
    ],
    "options": [
        [("origin", 4, "原版-设置界面"), ("translated", 4, "汉化-设置界面")],
        [("origin", 40, "原版-选项改值"), ("translated", 40, "汉化-选项改值")],
    ],
    "save": [
        [("origin", 2, "原版-存档菜单项"), ("translated", 2, "汉化-存档菜单项")],
        [("origin", 3, "原版-存档确认框"), ("translated", 3, "汉化-存档确认框")],
    ],
    "bag": [
        [("origin", 14, "原版-道具口袋"), ("translated", 14, "汉化-道具口袋")],
        [("origin", 160, "原版-精灵球口袋"), ("translated", 160, "汉化-精灵球口袋")],
        [("origin", 170, "原版-招式学习器口袋"), ("translated", 170, "汉化-招式学习器口袋")],
        [("origin", 182, "原版-树果口袋"), ("translated", 182, "汉化-树果口袋")],
    ],
    "dex": [
        [("origin", 16, "原版-图鉴列表"), ("translated", 16, "汉化-图鉴列表")],
        [("origin", 157, "原版-图鉴条目页"), ("translated", 157, "汉化-图鉴条目页")],
    ],
    "navigator": [
        [("origin", 24, "原版-导航器主菜单"), ("translated", 24, "汉化-导航器主菜单")],
        [("origin", 110, "原版-训练家之眼列表"), ("translated", 110, "汉化-训练家之眼列表")],
        [("origin", 118, "原版-训练家之眼详情"), ("translated", 118, "汉化-训练家之眼详情")],
    ],
    "pokemon_menu": [
        [("origin", 14, "原版-队伍列表"), ("translated", 14, "汉化-队伍列表")],
        [("origin", 49, "原版-队伍动作菜单"), ("translated", 49, "汉化-队伍动作菜单")],
        [("origin", 61, "原版-摘要信息页"), ("translated", 61, "汉化-摘要信息页")],
        [("origin", 72, "原版-摘要能力页"), ("translated", 72, "汉化-摘要能力页")],
        [("origin", 83, "原版-摘要招式页"), ("translated", 83, "汉化-摘要招式页")],
        [("origin", 94, "原版-华丽大赛页"), ("translated", 94, "汉化-华丽大赛页")],
    ],
    "newgame_name_male": [
        [("origin", 1, "原版-标题（保留日版）"), ("translated", 1, "汉化-标题（保留日版）")],
        [("translated", 21, "汉化-名字候选")],
        [("translated", 23, "汉化-名字确认")],
        [("translated", 29, "汉化-存档确认")],
    ],
}


def get_font(size: int):
    for cand in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
                 r"C:\Windows\Fonts\simsun.ttc"):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                continue
    return ImageFont.load_default()


def latest_run(scene: str) -> Path:
    dirs = sorted((BASE / scene).iterdir(), key=lambda p: p.name)
    if not dirs:
        raise FileNotFoundError(f"no bot run for {scene}")
    return dirs[-1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", default="20261218")
    args = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    bg = (24, 24, 24)
    font = get_font(13)
    cell_w, cell_h = 480, 320
    row_h = 346
    canvas_w = 984
    for scene, rows in LAYOUT.items():
        run = latest_run(scene)
        canvas_h = 6 + row_h * len(rows)
        canvas = Image.new("RGB", (canvas_w, canvas_h), bg)
        d = ImageDraw.Draw(canvas)
        for r, cells in enumerate(rows):
            base_y = 10 + r * row_h
            for c, (side, seq, caption) in enumerate(cells):
                x = 8 + c * 488
                d.text((x, base_y), caption, fill=(255, 230, 120), font=font)
                im = Image.open(run / side / f"{seq:03d}.png").convert("RGB")
                if im.size != (240, 160):
                    im = im.resize((240, 160), Image.NEAREST)
                im2 = im.resize((cell_w, cell_h), Image.NEAREST)
                canvas.paste(im2, (x, base_y + 16))
        out = OUT_DIR / f"{scene}_{args.date}.png"
        canvas.save(out)
        print(f"{scene}: {run.name} -> {out} ({canvas_w}x{canvas_h})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
