#!/usr/bin/env python3
"""红宝石 master_ball_catch_pc 场景四版本对比图（2x NEAREST，文本提示为主）。

列：原始日版 / 我方翻译 / 美版汉化 / 第三方汉化 0.6
行：投出大师球提示、捕获提示、昵称询问（含是/否框）、送电脑提示逐字/完整、
    队伍动作菜单、战斗主菜单、背包精灵球口袋、大师球使用菜单。

文本提示行裁出文本框（昵称询问/送电脑行同时保留右侧是/否框），菜单行整帧；
全部 2x NEAREST，不缩放；同一行四列使用同一裁剪框与倍率。
注：美版汉化参考 run 的敌方物种未锁定（金手指遇敌表地址与日版不同），仅用于文案对照。

用法：
    python scripts/scene/build_master_ball_catch_pc_4ver_sheet.py \
        --out images/POKEMON_RUBY_AXVJ00/master_ball_catch_pc_4ver_20261222.png

默认自动取 work/POKEMON_RUBY_AXVJ00/bot/master_ball_catch_pc/{our,us,third}/ 下最新 run。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SCENE_ROOT = ROOT / "work/POKEMON_RUBY_AXVJ00/bot/master_ball_catch_pc"
DEFAULT_OUT = ROOT / "images/POKEMON_RUBY_AXVJ00/master_ball_catch_pc_4ver_20261222.png"

SCALE = 2
GAP = 8
LABEL_W = 230
HEADER_H = 34
LABEL_H = 22

# (行标题, 帧号, 裁剪框(x0,y0,x1,y1))
ROWS = (
    ("投出大师球提示", 215, (0, 96, 240, 160)),
    ("捕获提示", 427, (0, 96, 240, 160)),
    ("昵称询问（是/否框）", 438, (0, 32, 240, 160)),
    ("送电脑提示逐字", 447, (0, 32, 240, 160)),
    ("送电脑提示完整", 455, (0, 32, 240, 160)),
    ("队伍动作菜单", 13, (0, 0, 240, 160)),
    ("战斗主菜单", 80, (0, 0, 240, 160)),
    ("背包精灵球口袋", 107, (0, 0, 240, 160)),
    ("大师球使用菜单", 116, (0, 0, 240, 160)),
)
COLUMNS = (
    ("jp", "原始日版 Ruby", "origin"),
    ("our", "我方翻译 Ruby", "translated"),
    ("us", "美版汉化 Ruby", "translated"),
    ("third", "第三方汉化 Ruby 0.6", "translated"),
)


def get_font(size: int):
    for cand in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                continue
    return ImageFont.load_default()


def latest_run(variant: str) -> Path:
    root = SCENE_ROOT / variant
    cands = sorted(
        [d for d in root.iterdir() if (d / "manifest.json").is_file()]
        if root.is_dir()
        else [],
        key=lambda p: p.name,
    )
    if not cands:
        raise SystemExit(f"[ERR] 缺少采集 run: {root}/<stamp>/manifest.json")
    return cands[-1]


def pick_runs(args) -> dict[str, Path]:
    runs = {}
    for key, variant in (("our", "our"), ("us", "us"), ("third", "third")):
        given = getattr(args, f"{key}_run")
        runs[key] = Path(given) if given else latest_run(variant)
    # 原始日版取我方 run 的 origin 侧（同一场景同一存档）
    runs["jp"] = runs["our"]
    for k, v in runs.items():
        m = json.loads((v / "manifest.json").read_text(encoding="utf-8"))
        print(f"[run] {k:5s} {v.name} translated={Path(m['roms']['translated']['path']).name}")
    return runs


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--our-run", default=None)
    ap.add_argument("--us-run", default=None)
    ap.add_argument("--third-run", default=None)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    runs = pick_runs(args)
    font_head = get_font(18)
    font_label = get_font(15)

    col_w = 240 * SCALE
    width = LABEL_W + GAP + len(COLUMNS) * col_w + (len(COLUMNS) - 1) * GAP
    row_heights = [
        (y1 - y0) * SCALE + LABEL_H + GAP for _label, _fr, (_x0, y0, _x1, y1) in ROWS
    ]
    height = HEADER_H + sum(row_heights) + GAP + 24
    canvas = Image.new("RGB", (width, height), (24, 24, 24))
    draw = ImageDraw.Draw(canvas)

    for ci, (_key, title, _side) in enumerate(COLUMNS):
        x = LABEL_W + GAP + ci * (col_w + GAP)
        draw.text((x + 4, 6), title, fill=(255, 230, 120), font=font_head)
    draw.text((4, 8), "2x NEAREST", fill=(170, 170, 170), font=font_label)

    y = HEADER_H
    for ri, (label, frame, box) in enumerate(ROWS):
        x0, y0, x1, y1 = box
        cw, ch = (x1 - x0) * SCALE, (y1 - y0) * SCALE
        draw.text((4, y + 2), f"{label}  帧{frame:03d}", fill=(235, 235, 235), font=font_label)
        y += LABEL_H
        for ci, (key, _title, side) in enumerate(COLUMNS):
            p = runs[key] / side / f"{frame:03d}.png"
            im = Image.open(p).convert("RGB").crop(box)
            im = im.resize((cw, ch), Image.NEAREST)
            x = LABEL_W + GAP + ci * (col_w + GAP)
            canvas.paste(im, (x, y))
        y += row_heights[ri] - LABEL_H

    draw.text((4, height - 20),
              "注：美版汉化参考 run 未锁定同一敌方物种（夜巡灵），仅用于文案对照；2x NEAREST。",
              fill=(170, 170, 170), font=font_label)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.out)
    print(f"saved {args.out} {canvas.size} rows={len(ROWS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
