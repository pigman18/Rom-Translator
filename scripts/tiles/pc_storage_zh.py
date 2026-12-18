#!/usr/bin/env python3
"""PC 盒子静态标签汉化：从 CN 版同位置复制 tile。

已实测（2026-12-13）：
- JP/CN 的盒子 header / misc 图块集都是 **lz77_swap**，不是标准 LZ77；
  用标准解压会得到错位字节，误判成「动态文字」。
- JP header（box_panel.asm 已重定位到 0x08EC5000）与运行时 BG0 0x5000
  的 47 个 tile 逐字节一致；misc 0x0838C320 与 BG1 0x6800 的 85 个 tile
  逐字节一致。说明这些标签是静态预渲染 tile。
- CN 版同场景的标题 tile ID 与 JP 完全相同（0x280..0x294），可 1:1 复制；
  关闭/返回/队伍标题的 tile ID 不同，但屏幕格位相同，按格位复制。

输出：
  configs/POKEMON_RUBY_AXVJ00/hook/assets/pcbox_header_zh.lz
  configs/POKEMON_RUBY_AXVJ00/hook/assets/pc_storage_ui_zh.lz
  work/_check/pc_storage_zh/*.png（预览）
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from util.tiles_patcher import lz77_compress, lz77_decompress  # noqa: E402

JP_ROM = ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba"
CN_ROM = ROOT / "roms/translated/宝可梦红宝石美版汉化.gba"
BOX_PANEL_ASM = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/patches/box_panel.asm"
OUT_DIR = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"
PREVIEW_DIR = ROOT / "work/_check/pc_storage_zh"

JP_HEADER_SRC = 0x0838BF44      # 原 header gfx（box_panel 已搬到 0x08EC5000）
JP_MISC_SRC = 0x0838C320        # 盒子按钮/标签 gfx
CN_HEADER_SRC = 0x08E8DEC0
CN_MISC_SRC = 0x08E8E244
JP_MISC_BASE_TILE = 0x340       # misc gfx 在 VRAM 0x6800 -> tile 0x340


def read_box_panel_header() -> bytes:
    txt = BOX_PANEL_ASM.read_text(encoding="utf-8")
    m = re.search(r"\.org 0x08EC5000\n(.*?)\n\.org 0x08EC6000", txt, re.S)
    if not m:
        raise SystemExit("box_panel.asm 里找不到 0x08EC5000 数据块")
    data = bytearray()
    for ln in m.group(1).splitlines():
        ln = ln.strip()
        if not ln.startswith(".db"):
            continue
        for tok in ln[3:].split(","):
            tok = tok.strip()
            if tok:
                data.append(int(tok, 0))
    return bytes(data)


def lz_at(rom: bytes, addr: int) -> bytes:
    return lz77_decompress(rom[addr - 0x08000000:], swap=True)


def copy_tile(dst: bytearray, dst_tile: int, src: bytes, src_tile: int, base: int = JP_MISC_BASE_TILE) -> None:
    d = (dst_tile - base) * 32
    s = (src_tile - base) * 32
    if d < 0 or s < 0 or d + 32 > len(dst) or s + 32 > len(src):
        raise SystemExit(f"tile 越界: dst={dst_tile:#x} src={src_tile:#x}")
    dst[d:d + 32] = src[s:s + 32]


def render(gfx: bytes, pal: list[int], name: str, cols: int = 16) -> None:
    n = len(gfx) // 32
    rows = (n + cols - 1) // cols
    sc = 4
    im = Image.new("RGB", (cols * 8 * sc, rows * 8 * sc), (24, 24, 24))
    px = im.load()

    def rgb(c: int) -> tuple[int, int, int]:
        return ((c & 31) * 8, ((c >> 5) & 31) * 8, ((c >> 10) & 31) * 8)

    for t in range(n):
        for y in range(8):
            for x in range(8):
                b = gfx[t * 32 + y * 4 + x // 2]
                idx = (b & 0xF) if x % 2 == 0 else (b >> 4)
                col = rgb(pal[idx])
                for dy in range(sc):
                    for dx in range(sc):
                        px[(t % cols) * 8 * sc + x * sc + dx,
                           (t // cols) * 8 * sc + y * sc + dy] = col
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    im.save(PREVIEW_DIR / name)


def main() -> int:
    jp = JP_ROM.read_bytes()
    cn = CN_ROM.read_bytes()

    jp_header = bytearray(lz77_decompress(read_box_panel_header(), swap=True))
    jp_misc = bytearray(lz_at(jp, JP_MISC_SRC))
    cn_header = lz_at(cn, CN_HEADER_SRC)
    cn_misc = lz_at(cn, CN_MISC_SRC)

    # 1) 标题：CN/JP tile ID 完全相同（0x280..0x294 -> offset 0..20）
    for t in range(21):
        jp_header[t * 32:(t + 1) * 32] = cn_header[t * 32:(t + 1) * 32]

    # 2) 队伍标题（frame 172，BG1 rows0-1 cols10-17）
    party = [
        (0x360, 0x364), (0x361, 0x365), (0x362, 0x366), (0x363, 0x367),
        (0x364, 0x368), (0x365, 0x369), (0x366, 0x36A), (0x367, 0x36B),
        (0x369, 0x36E), (0x36A, 0x36F), (0x36B, 0x370), (0x36C, 0x371),
        (0x36D, 0x372), (0x36E, 0x373), (0x36F, 0x374), (0x370, 0x375),
    ]
    # 3) 关闭盒子（frame 084，BG1 rows0-1 cols22-29）
    #    左列 0x371/0x37A 也是文字 tile（JP 残留「ス」笔画），必须一起换；
    #    CN 对应 0x377/0x380 是干净背景。
    close = [
        (0x371, 0x377), (0x37A, 0x380),
        (0x372, 0x378), (0x373, 0x379), (0x374, 0x37A), (0x375, 0x37B),
        (0x376, 0x37C), (0x377, 0x37D), (0x378, 0x37E), (0x379, 0x37F),
        (0x37B, 0x381), (0x37C, 0x382), (0x37D, 0x383), (0x37E, 0x384),
        (0x37F, 0x385), (0x380, 0x386), (0x381, 0x387), (0x382, 0x388),
    ]
    # 4) 返回（frame 084，BG1 rows17-18 cols17-20）
    back = [
        (0x354, 0x355), (0x355, 0x356), (0x356, 0x357), (0x357, 0x358),
        (0x358, 0x35B), (0x359, 0x35C), (0x35A, 0x35D), (0x35B, 0x35E),
    ]
    for jt, ct in party + close + back:
        copy_tile(jp_misc, jt, cn_misc, ct)

    hdr_lz = lz77_compress(bytes(jp_header), swap=True)
    misc_lz = lz77_compress(bytes(jp_misc), swap=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "pcbox_header_zh.lz").write_bytes(hdr_lz)
    (OUT_DIR / "pc_storage_ui_zh.lz").write_bytes(misc_lz)

    # 预览调色板：header bank1 / misc bank2（JP ROM 内）
    def pal_at(rom: bytes, addr: int) -> list[int]:
        return [struct.unpack_from("<H", rom, addr - 0x08000000 + 2 * i)[0] for i in range(16)]

    render(bytes(jp_header), pal_at(jp, 0x0838BF24), "header_zh.png")
    render(bytes(jp_misc), pal_at(jp, 0x0838C2E0), "misc_zh.png")

    print(f"header: {len(hdr_lz)}B 压缩（解压 {len(jp_header)}B）")
    print(f"misc  : {len(misc_lz)}B 压缩（解压 {len(jp_misc)}B，原位槽 1130B）")
    print(f"输出: {OUT_DIR}")
    print(f"预览: {PREVIEW_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
