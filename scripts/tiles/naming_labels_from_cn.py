#!/usr/bin/env python3
"""页签索引色 PNG（火红风格）：かな→平假 / カナ→片假，用游戏 small.bdf，16x8 不扩几何；ABC 不动。

- 取日版 tag4/tag5(16x8=2 tile) 索引网格；
- 假名字形(idx2/3/4)清回强调色填充(tag4=idx15 紫, tag5=idx7 绿)；
- small.bdf 字形(墨约 9x8)缩到每字 8x8，画 idx2；
- 输出 mode P 索引色 PNG（naming_lab{4,5}.0.png，保留 idx15/7 与 idx2 索引）。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
JP = (ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba").read_bytes()
BDF = ROOT / "configs/POKEMON_RUBY_AXVJ00/fonts/small.bdf"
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


def parse_bdf(p):
    gl = {}; cur = None; bm = False
    for line in open(p, encoding="latin-1"):
        line = line.rstrip("\n")
        if line.startswith("STARTCHAR"): cur = {}
        elif line.startswith("ENCODING"): cur["enc"] = int(line.split()[1])
        elif line.startswith("BBX"): cur["bbx"] = tuple(int(x) for x in line.split()[1:5])
        elif line.startswith("BITMAP"): bm = True; cur["bm"] = []
        elif line.startswith("ENDCHAR"):
            if cur and cur.get("bm") is not None: gl[cur["enc"]] = cur
            bm = False
        elif bm: cur["bm"].append(line)
    return gl


def gimg(G, cp):
    g = G[cp]; w, h = g["bbx"][0], g["bbx"][1]; rows = g["bm"]; nb = (w + 7) // 8; tot = nb * 8
    im = Image.new("L", (w, h), 0); px = im.load()
    for y in range(min(h, len(rows))):
        bits = int(rows[y], 16)
        for x in range(w):
            if (bits >> (tot - 1 - x)) & 1: px[x, y] = 255
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def grid(addr, w):
    o = addr - 0x08000000; d = JP[o:o + (w // 8) * 32]
    G = [[0] * w for _ in range(8)]
    for ti in range(w // 8):
        for y in range(8):
            for x in range(0, 8, 2):
                b = d[ti * 32 + y * 4 + x // 2]
                for k, xx in enumerate((x, x + 1)):
                    G[y][ti * 8 + xx] = (b >> (4 * k)) & 0xF
    return G


def to_bytes(G, w):
    out = bytearray()
    for ti in range(w // 8):
        for y in range(8):
            for x in range(0, 8, 2):
                out.append((G[y][ti * 8 + x] & 0xF) | ((G[y][ti * 8 + x + 1] & 0xF) << 4))
    return bytes(out)


def build(G, addr, text, fill, W=16):
    g = grid(addr, W)
    for y in range(8):
        for x in range(W):
            if g[y][x] in (2, 3, 4): g[y][x] = fill
    n = len(text); cell = W // n
    for i, ch in enumerate(text):
        gi = gimg(G, ord(ch)).resize((cell - 1, 7), Image.LANCZOS).point(lambda v: 255 if v >= 110 else 0)
        ox = i * cell + (cell - gi.width) // 2
        oy = (8 - gi.height) // 2
        for y in range(gi.height):
            for x in range(gi.width):
                if gi.getpixel((x, y)): g[oy + y][ox + x] = 2
    return to_bytes(g, W)


def main():
    G = parse_bdf(BDF)
    b4 = build(G, 0x083A2D98, "平假", 15)
    b5 = build(G, 0x083A2DD8, "片假", 7)
    for td in TILE_DIRS:
        save_indexed_png(b4, 16, 8, td / "naming_lab4.0.png")
        save_indexed_png(b5, 16, 8, td / "naming_lab5.0.png")
    print("lab4", len(b4), "lab5", len(b5))


if __name__ == "__main__":
    main()
