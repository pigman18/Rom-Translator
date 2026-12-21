#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档103: 从原版 ROM `0x083BC384` 读 2048B 精灵表与 `0x083BC364` 调色板；仅重画 flat tile 9..24 为 32×32「决定/取消」，用索引 1/2/5，其余 48 tile 原样保留。

"""标记确认弹窗文本精灵（0x083BC384 精灵表内 32x32 文本块）→ 中文。

现象：领航员 → 状态 → 查找 → 详情 → A 的标记确认弹窗右侧显示日文
`けってい / やめる`。经帧 OAM 取证（_probe_nav_search_menu 帧 114）：
  OAM idx000 = 32x32 tile 0x1EB..0x1FA，pal7，位于 (192,104)；
  图块来自未压缩 4bpp 精灵表 0x083BC384（调色板 0x083BC364 共 16 色），
  文本块为表内 flat tile 9..24（32x32）。
  pal1=白底，pal2=黑字，pal5=灰阴影（原日文即 +1,+1 阴影）。

脚本从原版 ROM 取该精灵表（与 `tiles_patcher.py export` 导出一致），
用 normal.bdf（12px 中文字）重画 flat tile 9..24：
  第一行 决定（x=4/16, y=1），第二行 取消（x=4/16, y=16），
  然后输出整张 32x128 PNG（其余 tile 原样保留），供
`tiles_patcher.py import` / 流水线 tiles 阶段导入。

用法：
  python scripts/tiles/marking_popup_text.py
  python scripts/tiles/marking_popup_text.py --out path/to/0x083BC384_00.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba"
BDF = ROOT / "configs/POKEMON_RUBY_AXVJ00/fonts/normal.bdf"
OUT = ROOT / "configs/POKEMON_RUBY_AXVJ00/tiles/0x083BC384_00.png"

GFX_ADDR = 0x083BC384
PAL_ADDR = 0x083BC364
RAW_SIZE = 0x800
TEXT_TILE0 = 9          # flat tile index in the 64-tile sheet
BG, INK, SHADOW = 1, 2, 5


def parse_bdf(path: Path) -> dict[int, list[str]]:
    glyphs: dict[int, list[str]] = {}
    enc = None
    rows: list[str] = []
    bm = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("STARTCHAR"):
            enc, rows, bm = None, [], False
        elif line.startswith("ENCODING"):
            enc = int(line.split()[1])
        elif line.startswith("BITMAP"):
            bm = True
        elif line.startswith("ENDCHAR"):
            if enc is not None:
                glyphs[enc] = rows
            bm = False
        elif bm:
            rows.append(line.strip())
    return glyphs


def rgb555_rgb(v: int) -> tuple[int, int, int]:
    r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def render_sheet(rom: bytes) -> Image.Image:
    pal = [rgb555_rgb(rom[PAL_ADDR - 0x08000000 + i * 2]
                      | (rom[PAL_ADDR - 0x08000000 + i * 2 + 1] << 8))
           for i in range(16)]
    raw = rom[GFX_ADDR - 0x08000000:GFX_ADDR - 0x08000000 + RAW_SIZE]
    img = Image.new("RGBA", (32, 128))
    px = img.load()
    for k in range(64):                 # flat tile k → 32x128 raster (4 tiles/row)
        tx, ty = (k % 4) * 8, (k // 4) * 8
        for y in range(8):
            for x in range(8):
                b = raw[k * 32 + y * 4 + x // 2]
                idx = (b & 15) if (x & 1) == 0 else (b >> 4)
                if idx:
                    px[tx + x, ty + y] = (*pal[idx], 255)
    return img


def put_text_block(img: Image.Image, glyphs: dict[int, list[str]]) -> None:
    # 32x32 逻辑画布（4x4 tile，行优先），对应 flat tile 9..24
    canvas = [[BG] * 32 for _ in range(32)]
    ink = [[False] * 32 for _ in range(32)]

    def stamp(cp: int, gx: int, gy: int) -> None:
        rows = glyphs[cp]
        for r, row in enumerate(rows[:16]):
            bits = int(row, 16)
            for c in range(16):
                if (bits >> (15 - c)) & 1:
                    x, y = gx + c, gy + r
                    if 0 <= x < 32 and 0 <= y < 32:
                        ink[y][x] = True

    # 第一行 决定，第二行 取消（各两字，12px 步进，整体居中）
    stamp(ord("决"), 4, 1)
    stamp(ord("定"), 16, 1)
    stamp(ord("取"), 4, 16)
    stamp(ord("消"), 16, 16)

    for y in range(32):
        for x in range(32):
            if ink[y][x]:
                canvas[y][x] = INK
            elif y > 0 and x > 0 and ink[y - 1][x - 1]:
                canvas[y][x] = SHADOW

    # 写回 32x128 精灵表的 flat tile 9..24（每行 4 tile）
    px = img.load()
    pal_img = _palette_rgba(img)
    for j in range(16):
        k = TEXT_TILE0 + j
        tx, ty = (k % 4) * 8, (k // 4) * 8
        sy, sx = (j // 4) * 8, (j % 4) * 8
        for y in range(8):
            for x in range(8):
                idx = canvas[sy + y][sx + x]
                px[tx + x, ty + y] = pal_img[idx]


_PALETTE_CACHE: list[tuple[int, int, int]] = []


def _palette_rgba(img: Image.Image):
    # 从传入表里取出实际 16 色（白/黑/灰都可在原图找到；缺色用已知常量兜底）
    if _PALETTE_CACHE:
        return _PALETTE_CACHE + [(0, 0, 0)] * (16 - len(_PALETTE_CACHE))
    rom = ROM.read_bytes()
    pal = [rgb555_rgb(rom[PAL_ADDR - 0x08000000 + i * 2]
                      | (rom[PAL_ADDR - 0x08000000 + i * 2 + 1] << 8))
           for i in range(16)]
    _PALETTE_CACHE.extend(pal)
    return pal


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    rom = ROM.read_bytes()
    img = render_sheet(rom)
    put_text_block(img, parse_bdf(BDF))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"wrote {out} ({img.size[0]}x{img.size[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
