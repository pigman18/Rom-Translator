#!/usr/bin/env python3
"""页签 raw 4bpp（火红风格）：かな→平假 / カナ→片假，用游戏 small.bdf，16x8 不扩几何；ABC 不动。

- 取日版 tag4/tag5(16x8=2 tile) 索引网格；
- 假名字形(idx2/3/4)清回强调色填充(tag4=idx15 紫, tag5=idx7 绿)；
- small.bdf 字形(墨约 9x8)缩到每字 8x8，画 idx2；
- 输出每张 64B。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
JP = (ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba").read_bytes()
BDF = ROOT / "configs/POKEMON_RUBY_AXVJ00/fonts/small.bdf"
OUT = Path(__file__).resolve().parent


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
    (OUT / "lab4.bin").write_bytes(b4)
    (OUT / "lab5.bin").write_bytes(b5)
    A = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"
    (A / "naming_lab4.bin").write_bytes(b4)
    (A / "naming_lab5.bin").write_bytes(b5)
    print("lab4", len(b4), "lab5", len(b5))


if __name__ == "__main__":
    main()
