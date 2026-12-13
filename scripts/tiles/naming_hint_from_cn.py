#!/usr/bin/env python3
"""底部提示条 raw 4bpp（17 tile，0x083A20B8）：A键确定 / R键，small 字体，条纹底。

- 读日版 0x083A20B8 起 17 tile（原 0x15..0x25）；
- tile0..9 = A 提示（x0..80），tile10 = 0x1F 间隔，tile11..14 = R 提示（x88..120），tile15/16 保留；
- 背景行对条纹 idx2/idx1；字 small.bdf → idx12(米白 F0E8F0)。
输出 544B。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
JP = (ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba").read_bytes()
BDF = ROOT / "configs/POKEMON_RUBY_AXVJ00/fonts/small.bdf"
OUT = Path(__file__).resolve().parent
ROW_BG = [2, 2, 1, 1, 2, 2, 1, 1]
INK = 12


def parse(p):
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


def tiles(addr, n):
    o = addr - 0x08000000; d = JP[o:o + n * 32]
    G = [[0] * (n * 8) for _ in range(8)]
    for ti in range(n):
        for y in range(8):
            for x in range(0, 8, 2):
                b = d[ti * 32 + y * 4 + x // 2]
                for k, xx in enumerate((x, x + 1)):
                    G[y][ti * 8 + xx] = (b >> (4 * k)) & 0xF
    return G


def to_bytes(G, n):
    out = bytearray()
    for ti in range(n):
        for y in range(8):
            for x in range(0, 8, 2):
                out.append((G[y][ti * 8 + x] & 0xF) | ((G[y][ti * 8 + x + 1] & 0xF) << 4))
    return bytes(out)


def draw(G, x0, text, cell_h=7):
    G_ = G
    n = len(text); cell = 16 if text != "" else 16
    x = x0
    for ch in text:
        if ch == " ":
            x += 5; continue
        gi = gimg(GLYPH, ord(ch))
        if gi.height > 7:                                  # 等比缩到高 7（不横向拉伸）
            w2 = max(1, round(gi.width * 7 / gi.height))
            gi = gi.resize((w2, 7), Image.LANCZOS)
        gi = gi.point(lambda v: 255 if v >= 110 else 0)
        oy = (8 - gi.height) // 2
        for y in range(gi.height):
            for xx in range(gi.width):
                if gi.getpixel((xx, y)) and 0 <= x + xx < len(G[0]):
                    G[oy + y][x + xx] = INK
        x += gi.width + 1


def main():
    global GLYPH
    GLYPH = parse(BDF)
    N = 17
    G = tiles(0x083A20B8, N)
    # 重建提示两段背景
    for ti in list(range(0, 10)) + [10] + list(range(11, 15)):
        ox = ti * 8
        for y in range(8):
            for x in range(8):
                G[y][ox + x] = ROW_BG[y]
    # A确定（x0..80 居中）与 R键（x88..120）
    # 先算宽度
    def gwb(ch):
        gi = gimg(GLYPH, ord(ch))
        if gi.height > 7:
            return max(1, round(gi.width * 7 / gi.height)) + 1
        return gi.width + 1

    def width(text):
        return sum(5 if c == " " else gwb(c) for c in text)
    ta = "A确定"; wa = width(ta)
    draw(G, max(0, (80 - wa) // 2), ta)
    tr = "R键"
    draw(G, 88, tr)
    b = to_bytes(G, N)
    (OUT / "hint.bin").write_bytes(b)
    A = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"
    (A / "naming_hint.bin").write_bytes(b)
    print("hint", len(b))


if __name__ == "__main__":
    main()
