#!/usr/bin/env python3
"""生成命名按钮的索引色 PNG 帧（naming_btn_{back,ok}.0.png），供 tiles 管线导入。

- 取日版 40x24 按钮的调色板索引网格；
- 内圈黄面里日版假名字形(idx2/10)清回面色 idx11；
- 叠加 CN 对应按钮内圈的深色字形(idx2/10)；
- 其余（整圈描边 idx13/1/12、ok 的 idx14 E 环、B BUTTON/START 行）全部原样。
- 输出 mode P 索引色 PNG（保留 idx12/idx14 同色不同索引，meta 标 indexed_png=true）。
注意：绝不改变任何调色板索引——idx14 就是「おわる」脉冲高亮的颜色，必须保留。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
JP = (ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba").read_bytes()
CN = (ROOT / "roms/translated/宝可梦红宝石美版汉化.gba").read_bytes()
PAL_ADDR = 0x083A36C8
TILE_DIRS = [
    ROOT / "configs/POKEMON_RUBY_AXVJ00/tiles",
    ROOT / "configs/POKEMON_SAPP_AXPJ00/tiles",
]


def palette_rgb():
    o = PAL_ADDR - 0x08000000
    out = []
    for i in range(16):
        v = JP[o + i * 2] | (JP[o + i * 2 + 1] << 8)
        out.append(((v & 31) << 3, ((v >> 5) & 31) << 3, ((v >> 10) & 31) << 3))
    return out


def save_indexed_png(data, w, h, out_path):
    img = Image.new("P", (w, h), 0)
    px = img.load()
    tw = w // 8
    for ti in range((w // 8) * (h // 8)):
        ox, oy = (ti % tw) * 8, (ti // tw) * 8
        for y in range(8):
            for x in range(0, 8, 2):
                b = data[ti * 32 + y * 4 + x // 2]
                px[ox + x, oy + y] = b & 0xF
                px[ox + x + 1, oy + y] = (b >> 4) & 0xF
    img.putpalette([c for rgb in palette_rgb() for c in rgb])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, transparency=0)


def grid(rom, addr, w, h):
    o = addr - 0x08000000
    data = rom[o:o + (w // 8) * (h // 8) * 32]
    tw = w // 8; G = [[0] * w for _ in range(h)]
    for ti in range((w // 8) * (h // 8)):
        off = ti * 32; ox = (ti % tw) * 8; oy = (ti // tw) * 8
        for y in range(8):
            for x in range(0, 8, 2):
                b = data[off + y * 4 + x // 2]
                for k, xx in enumerate((x, x + 1)):
                    G[oy + y][ox + xx] = (b >> (4 * k)) & 0xF
    return G


def to_bytes(G, w, h):
    tw = w // 8; out = bytearray()
    for ti in range((w // 8) * (h // 8)):
        ox, oy = (ti % tw) * 8, (ti // tw) * 8
        for y in range(8):
            for x in range(0, 8, 2):
                out.append((G[oy + y][ox + x] & 0xF) | ((G[oy + y][ox + x + 1] & 0xF) << 4))
    return bytes(out)


def build(jp_addr, cn_addr, zone):
    G = grid(JP, jp_addr, 40, 24)
    C = grid(CN, cn_addr, 40, 24)
    x0, y0, x1, y1 = zone
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if G[y][x] in (2, 10):
                G[y][x] = 11
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if C[y][x] in (2, 10):
                G[y][x] = C[y][x]
    return to_bytes(G, 40, 24)


def main():
    b = build(0x083A2618, 0x08E84D98, (7, 4, 32, 12))
    o = build(0x083A2818, 0x08E84F98, (7, 2, 32, 10))
    for td in TILE_DIRS:
        save_indexed_png(b, 40, 24, td / "naming_btn_back.0.png")
        save_indexed_png(o, 40, 24, td / "naming_btn_ok.0.png")
    print("back", len(b), "ok", len(o))


if __name__ == "__main__":
    main()
