#!/usr/bin/env python3
"""把汉字压扁渲染进 8px 高的 tile 条（命名键盘页签 / 底部提示用）。

## 背景与约束
命名界面里「页签标签(かな/カナ/ABC)」和「底部提示(Aボタンで けってい)」都是
**8 像素高**的图标/文字。汉字在 8px 高下必须压扁；CN 汉化版同样如此
（其「小写/大写/选择」也是 12×8 的压扁汉字），12 像素宽是实测可读的下限。

本脚本不写 ROM：只把汉字按「给定墨色索引」渲染到一张 PNG 条上，
供 ``tiles_patcher import`` 走正常压缩/指针流程。

## 用法
    python scripts/tiles/render_squashed_cjk.py \
        --font configs/POKEMON_RUBY_AXVJ00/fonts/normal.bdf \
        --palette configs/POKEMON_RUBY_AXVJ00/tiles/meta/0xXXXX_palette.png \
        --spec '[{"text":"平","width_px":16,"ink":2}, {"text":"英文","width_px":24,"ink":2}]' \
        --out work/_nm_lab/0x083A2D98_00.png --row-h 8

更常用：给定一段字符序列，按 tile 宽度（8 的倍数）排出整条，每字 12px 宽、
居中对齐，墨色用 ink 索引，其余透明（alpha=0）。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image


def parse_bdf(path: Path) -> dict[int, dict]:
    glyphs: dict[int, dict] = {}
    cur = None
    in_bitmap = False
    for line in path.read_text(encoding="latin-1").splitlines():
        if line.startswith("STARTCHAR"):
            cur = {}
        elif line.startswith("ENCODING") and cur is not None:
            cur["enc"] = int(line.split()[1])
        elif line.startswith("BBX") and cur is not None:
            cur["bbx"] = tuple(int(x) for x in line.split()[1:5])
        elif line.startswith("BITMAP") and cur is not None:
            in_bitmap = True
            cur["bm"] = []
        elif line.startswith("ENDCHAR"):
            if cur is not None and cur.get("bm") is not None:
                glyphs[cur["enc"]] = cur
            in_bitmap = False
        elif in_bitmap and cur is not None:
            cur["bm"].append(line)
    return glyphs


def glyph_mask(g: dict) -> Image.Image:
    """把 BDF 位图转成 L 模式（255=墨），裁到墨迹 bbox。"""
    w, h = g["bbx"][0], g["bbx"][1]
    rows = g["bm"]
    nbytes = (w + 7) // 8
    tot = nbytes * 8
    im = Image.new("L", (w, h), 0)
    px = im.load()
    for y in range(min(h, len(rows))):
        bits = int(rows[y], 16)
        for x in range(w):
            if (bits >> (tot - 1 - x)) & 1:
                px[x, y] = 255
    bbox = im.getbbox()
    return im.crop(bbox) if bbox else im


def render_strip(glyphs: dict[int, dict], text: str, tile_w_px: int, row_h: int,
                 ink_rgb: tuple[int, int, int], char_w: int = 12,
                 threshold: int = 95) -> Image.Image:
    """把 text 渲染到 tile_w_px × row_h 的条上，透明背景。"""
    W, H = tile_w_px, row_h
    canvas = Image.new("L", (W, H), 0)
    cps = [ord(c) for c in text if not c.isspace() or False]
    # 保留空格：空格按半个字宽
    layout = []  # (cp or None, advance)
    for c in text:
        if c == " ":
            layout.append((None, char_w // 2))
        else:
            layout.append((ord(c), char_w))
    total = sum(a for _, a in layout)
    x = max(0, (W - total) // 2)
    for cp, adv in layout:
        if cp is not None and cp in glyphs:
            gi = glyph_mask(glyphs[cp])
            tgt = gi.resize((max(1, adv - 1), H), Image.LANCZOS)
            tgt = tgt.point(lambda v: 255 if v >= threshold else 0)
            ox = adv - tgt.width
            for yy in range(H):
                for xx in range(tgt.width):
                    px_, py_ = x + xx + (ox // 2), yy
                    if 0 <= px_ < W and tgt.getpixel((xx, yy)):
                        canvas.putpixel((px_, py_), 255)
        x += adv
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    op = out.load()
    cm = canvas.load()
    for yy in range(H):
        for xx in range(W):
            if cm[xx, yy]:
                op[xx, yy] = (*ink_rgb, 255)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", required=True)
    ap.add_argument("--spec", required=True,
                    help='JSON: [{"text":"平","width_px":16,"ink":2}, ...]；'
                         '按顺序竖排? 否，横向拼成 PNG。多段时用 --separate-rows')
    ap.add_argument("--out", required=True)
    ap.add_argument("--row-h", type=int, default=8)
    ap.add_argument("--char-w", type=int, default=12)
    ap.add_argument("--ink-rgb", default="56,56,56",
                    help="墨色 RGB（默认 idx2=383838）")
    ap.add_argument("--threshold", type=int, default=95)
    a = ap.parse_args()

    glyphs = parse_bdf(Path(a.font))
    ink = tuple(int(v) for v in a.ink_rgb.split(","))
    spec = json.loads(a.spec)
    W = sum(int(s["width_px"]) for s in spec)
    out = Image.new("RGBA", (W, a.row_h), (0, 0, 0, 0))
    x = 0
    for s in spec:
        strip = render_strip(glyphs, s["text"], int(s["width_px"]), a.row_h,
                             ink, char_w=a.char_w, threshold=a.threshold)
        out.paste(strip, (x, 0))
        x += int(s["width_px"])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(a.out)
    print(f"写出 {a.out}  {W}x{a.row_h}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
