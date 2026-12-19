#!/usr/bin/env python3
"""红宝石开场剧情四版本译文效果对比大图（2x NEAREST）。

读取 intro_story_to_truck 场景最新三组采集：
  - 我方：--origin 日版 + --translated 我方产物（默认）
  - 美版汉化：--translated roms/translated/宝可梦红宝石美版汉化.gba
  - 第三方汉化：--translated roms/translated/红宝石日版汉化0.6.gba
每行一个剧情节点，四列依次为：原始日版 / 我方翻译 / 美版汉化 / 第三方汉化。
同一节点某版本若因分页拆成多帧（如我方断页），该列纵向放多帧，原尺寸整数倍。

输出：images/POKEMON_RUBY_AXVJ00/intro_story_to_truck_4ver_20261220.png
用法：python scripts/scene/build_intro_story_4ver_sheet.py [--bot-root work/POKEMON_RUBY_AXVJ00/bot/intro_story_to_truck]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BOT_ROOT = ROOT / "work/POKEMON_RUBY_AXVJ00/bot/intro_story_to_truck"
OUT = ROOT / "images/POKEMON_RUBY_AXVJ00/intro_story_to_truck_4ver_20261220.png"

SCALE = 2
CELL_W, CELL_H = 240 * SCALE, 160 * SCALE

# 四列：key, 标题, manifest 中 translated 路径分类关键字
COLUMNS = [
    ("jp", "原始日版 Ruby", None),
    ("our", "我方翻译 Ruby", "_translated.gba"),
    ("us", "美版汉化 Ruby", "美版汉化"),
    ("third", "第三方汉化 Ruby 0.6", "日版汉化0.6"),
]

# 行：(节点标签, 日版帧, 我方帧, 美版汉化帧, 第三方帧)；帧号从 1 起（manifest 序号）
ROWS = [
    ("标题画面", [1], [1], [1], [1]),
    ("主菜单", [2], [2], [2], [2]),
    ("开场问候：你好！让你久等了！", [6], [6], [6], [6]),
    ("欢迎来到宝可梦世界", [7], [7], [7], [7]),
    ("自我介绍：小田卷", [8], [8], [8], [8]),
    ("宝可梦博士", [9], [9], [9], [9]),
    ("“宝可梦”的含义", [10], [10], [10], [10]),
    ("世界各地都有宝可梦", [11, 12], [11], [11], [11]),
    ("人类与宝可梦共同生活 / 亲密的玩伴 / 可靠的搭档", [13, 14], [12, 13, 14], [12, 13], [12, 13]),
    ("齐心协力，与同伴对战", [15, 16], [15], [14], [14]),
    ("依然不算完全了解", [17], [16], [15], [15]),
    ("宝可梦身上隐藏着秘密", [18], [17], [16], [16]),
    ("投身研究 / 博士的使命", [19, 20], [18, 19, 20], [17, 18], [17, 18]),
    ("性别选择", [21, 22], [21], [19], [19]),
    ("姓名列表", [23], [22], [20], [20]),
    ("姓名确认 + 原来是{name}君啊？", [30], [29], [29], [27]),
    ("啊，原来是这样！", [31], [30], [30], [28]),
    ("你就是即将搬到我家乡未白镇的{name}君吧？", [32, 33], [31], [31], [29]),
    ("好了，你准备好了吗？", [34, 35], [32], [32], [30]),
    ("属于你自己的冒险即将拉开序幕。", [36], [33], [33], [31]),
    ("拿出勇气，投身宝可梦的世界，那里有梦想、冒险和友谊", [37, 38], [34, 35], [34], [32]),
    ("那里有梦想、冒险和友谊在等待着你！", [], [36], [35], [33]),
    ("那么，我在宝可梦研究所等着你过来哦。", [39], [37], [36], [34]),
    ("进入搬家卡车内部", [59], [59], [59], [59]),
    ("纸箱上印着宝可梦的LOGO。", [47], [45], [44], [42]),
    ("这是宝可梦牌物流服务。", [48], [46], [45], [43]),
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


def pick_runs(bot_root: Path) -> dict[str, Path]:
    found: dict[str, tuple[str, Path]] = {}
    for d in sorted(bot_root.iterdir(), key=lambda p: p.name):
        mf = d / "manifest.json"
        if not mf.is_file():
            continue
        m = json.loads(mf.read_text(encoding="utf-8"))
        tpath = str((m.get("roms") or {}).get("translated", {}).get("path", ""))
        for key, _title, kw in COLUMNS:
            if kw is None:
                continue
            if kw in tpath:
                found[key] = (d.name, d)
    missing = [k for k, _, kw in COLUMNS if kw is not None and k not in found]
    if missing:
        raise SystemExit(f"[ERR] 缺少采集 run 类型: {missing} (bot_root={bot_root})")
    out = {"jp": found["our"][1]}
    for key, _t, kw in COLUMNS:
        if kw is not None:
            out[key] = found[key][1]
    return out


def wrap_text(d: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot-root", type=Path, default=DEFAULT_BOT_ROOT)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    runs = pick_runs(args.bot_root)
    for k in ("jp", "our", "us", "third"):
        print(f"[run] {k:5s} {runs[k].name}")

    margin = 12
    gap = 8
    label_w = 310
    header_h = 86
    title_h = 30
    font_head = get_font(26)
    font_sub = get_font(13)
    font_label = get_font(19)
    font_small = get_font(14)

    width = margin * 2 + label_w + gap + len(COLUMNS) * CELL_W + (len(COLUMNS) - 1) * gap
    bg = (24, 24, 24)
    canvas = Image.new("RGB", (width, 100), bg)
    d = ImageDraw.Draw(canvas)

    # header
    for ci, (key, title, _kw) in enumerate(COLUMNS):
        x = margin + label_w + gap + ci * (CELL_W + gap)
        d.text((x + 4, margin + 6), title, fill=(255, 230, 120), font=font_head)
        sub = {
            "jp": "origin 帧（POKEMON_RUBY_AXVJ00.gba）",
            "our": "translated 帧（我方产物）",
            "us": "translated 帧（宝可梦红宝石美版汉化.gba）",
            "third": "translated 帧（红宝石日版汉化0.6.gba）",
        }[key]
        d.text((x + 4, margin + 42), sub, fill=(170, 170, 170), font=font_sub)

    y = header_h
    for ri, row in enumerate(ROWS):
        label = row[0]
        cells = [row[1 + i] for i in range(4)]
        max_n = max(len(c) for c in cells)
        row_h = 10 + max_n * CELL_H + 10
        # grow canvas
        new_h = y + row_h
        if new_h > canvas.height:
            bigger = Image.new("RGB", (width, new_h + 400), bg)
            bigger.paste(canvas, (0, 0))
            canvas = bigger
            d = ImageDraw.Draw(canvas)
        if ri % 2 == 0:
            d.rectangle((0, y, width, y + row_h), fill=(32, 32, 32))
        # label
        lines = wrap_text(d, label, font_label, label_w - 12)
        ty = y + 12
        for ln in lines:
            d.text((margin + 2, ty), ln, fill=(235, 235, 235), font=font_label)
            ty += 26
        # cells
        for ci, (key, _title, _kw) in enumerate(COLUMNS):
            x = margin + label_w + gap + ci * (CELL_W + gap)
            imgs = cells[ci]
            if not imgs:
                d.rectangle((x, y + 8, x + CELL_W - 1, y + 8 + CELL_H - 1), outline=(90, 90, 90))
                d.text((x + CELL_W // 2 - 40, y + 8 + CELL_H // 2 - 10),
                       "（无对应页）", fill=(140, 140, 140), font=font_small)
                continue
            for fi, seq in enumerate(imgs):
                p = runs[key] / ("origin" if key == "jp" else "translated") / f"{seq:03d}.png"
                im = Image.open(p).convert("RGB")
                if im.size != (240, 160):
                    raise SystemExit(f"[ERR] 帧尺寸异常 {p}: {im.size}")
                im2 = im.resize((CELL_W, CELL_H), Image.NEAREST)
                cy = y + 8 + fi * CELL_H
                canvas.paste(im2, (x, cy))
                d.rectangle((x, cy, x + 58, cy + 18), fill=(0, 0, 0))
                d.text((x + 3, cy + 1), f"{seq:03d}", fill=(255, 255, 0), font=font_sub)
        y += row_h

    # footer
    new_h = y + 40
    if new_h > canvas.height:
        bigger = Image.new("RGB", (width, new_h + 20), bg)
        bigger.paste(canvas, (0, 0))
        canvas = bigger
        d = ImageDraw.Draw(canvas)
    d.text((margin, y + 8),
           "场景 bot/scenes/POKEMON_RUBY_AXVJ00/intro_story_to_truck.lua ｜ 2x NEAREST ｜ "
           "左上角黄字为采集帧号（manifest 序号）",
           fill=(160, 160, 160), font=font_small)
    y += 40
    canvas = canvas.crop((0, 0, width, y))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.out)
    print(f"-> {args.out} ({width}x{y})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
