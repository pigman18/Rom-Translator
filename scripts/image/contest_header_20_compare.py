#!/usr/bin/env python3
"""华丽大赛结果页标题条 4 等级 × 5 类别：JP vs 汉化（表数据合成预览，只读）。

上排 = JP 表（0x083A6CB0 / 0x083A6D50 / 0x083A6DB4）+ JP 实帧 VRAM/pal；
下排 = CN 表（0x08E964B8）+ CN 实帧 VRAM/pal（与游戏内补丁同源）。
Normal/Cool 与 Beauty 另有 bot 实机帧验收；本图是 20 组表数据预览。
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
RANK_LABELS = ["普通级别", "超级级别", "高级级别", "大师级别"]
CAT_LABELS = ["帅气大赛", "美丽大赛", "可爱大赛", "聪明大赛", "强壮大赛"]

RANK_SRC = [(0, 0, 9), (0, 9, 8), (0, 17, 8), (2, 0, 9)]
CAT_SRC = [(2, 17, 10), (4, 0, 11), (4, 11, 10), (4, 21, 10), (6, 0, 10)]
JP_RANK_TABLES = [(0x083A6CB0, 0x083A6CC0), (0x083A6CD0, 0x083A6CE0),
                  (0x083A6CF0, 0x083A6D00), (0x083A6D10, 0x083A6D20)]
JP_CAT_TABLES = [0x083A6D50, 0x083A6D64, 0x083A6D78, 0x083A6D8C, 0x083A6DA0]
JP_CONTEST = 0x083A6DB4


def read_half(rom: bytes, addr: int, n: int) -> list[int]:
    return [struct.unpack_from("<H", rom, addr - 0x08000000 + i * 2)[0] for i in range(n)]


def cn_maps(cn_rom: bytes):
    table = cn_rom[0xE964B8:0xE964B8 + 512]

    def tw(row, col):
        return struct.unpack_from("<H", table, (row * 32 + col) * 2)[0]

    maps = []
    for r in range(4):
        rr, rc, rw = RANK_SRC[r]
        for c in range(5):
            cr, cc, cw = CAT_SRC[c]
            row1 = ([0xA0, 0xA1] + [tw(rr, rc + i) for i in range(rw)] + [0x10] * (9 - rw)
                    + [tw(cr, cc + i) for i in range(cw)] + [0x10] * (11 - cw))
            row2 = ([0xB0, 0xB1] + [tw(rr + 1, rc + i) for i in range(rw)] + [0x10] * (9 - rw)
                    + [tw(cr + 1, cc + i) for i in range(cw)] + [0x10] * (11 - cw))
            row1 += [0x10] * (24 - len(row1))
            row2 += [0x10] * (24 - len(row2))
            maps.append((row1, row2))
    return maps


def jp_maps(jp_rom: bytes):
    maps = []
    for r in range(4):
        t1, t2 = JP_RANK_TABLES[r]
        rank1 = read_half(jp_rom, t1, 8)
        rank2 = read_half(jp_rom, t2, 8)
        for c in range(5):
            ct = JP_CAT_TABLES[c]
            cat1 = read_half(jp_rom, ct, 5)
            cat2 = read_half(jp_rom, ct + 0x0A, 5)
            cont1 = read_half(jp_rom, JP_CONTEST, 5)
            cont2 = read_half(jp_rom, JP_CONTEST + 0x0A, 5)
            row1 = [0xA0, 0xA1] + rank1 + cat1 + [0x10] + cont1
            row2 = [0xB0, 0xB1] + rank2 + cat2 + [0x10] + cont2
            row1 += [0x10] * (24 - len(row1))
            row2 += [0x10] * (24 - len(row2))
            maps.append((row1, row2))
    return maps


def render(vram: bytes, palraw: bytes, row1: list[int], row2: list[int]) -> Image.Image:
    im = Image.new("RGB", (24 * 8, 16), (0, 0, 0))

    def pal(i):
        v = struct.unpack_from("<H", palraw, i * 2)[0]
        return ((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8)

    for r, row in enumerate((row1, row2)):
        for c, e in enumerate(row):
            tile = vram[(e & 0x3FF) * 32:((e & 0x3FF) + 1) * 32]
            bank = (e >> 12) & 0xF
            for y in range(8):
                for x in range(8):
                    idx = (tile[y * 4 + x // 2] >> (4 if x % 2 == 0 else 0)) & 0xF
                    if idx:
                        im.putpixel((c * 8 + x, r * 8 + y), pal(bank * 16 + idx))
    return im


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jp-rom", default=str(ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba"))
    ap.add_argument("--cn-rom", default=str(ROOT / "roms/translated/宝可梦红宝石美版汉化.gba"))
    ap.add_argument("--jp-frame", default=str(ROOT / "work/POKEMON_RUBY_AXVJ00/bot/_probe_contest_full/20261214T030506_934226/origin/329.png"))
    ap.add_argument("--cn-frame", default=str(ROOT / "work/POKEMON_RUBY_AXVJ00/bot/_probe_contest_full/20261214T021551_244113/translated/347.png"))
    ap.add_argument("-o", "--out", default="work/contest_header_20_compare.png")
    args = ap.parse_args()

    jp_rom = Path(args.jp_rom).read_bytes()
    cn_rom = Path(args.cn_rom).read_bytes()
    jp_vram = Path(args.jp_frame.replace(".png", ".vram.bin")).read_bytes()
    jp_pal = Path(args.jp_frame.replace(".png", ".pal.bin")).read_bytes()
    cn_vram = Path(args.cn_frame.replace(".png", ".vram.bin")).read_bytes()
    cn_pal = Path(args.cn_frame.replace(".png", ".pal.bin")).read_bytes()

    jp = jp_maps(jp_rom)
    cn = cn_maps(cn_rom)
    sc = 2
    strip_w, strip_h = 24 * 8 * sc, 16 * sc
    cell_w, cell_h = strip_w + 8, strip_h * 2 + 30
    W, H = cell_w * 5 + 8, cell_h * 4 + 56
    sheet = Image.new("RGB", (W, H), (28, 28, 32))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
        small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 11)
    except Exception:
        font = ImageFont.load_default()
        small = font
    dr.text((8, 4), "华丽大赛结果页标题条 4 等级 × 5 类别　上=日版　下=汉化（表数据合成预览）",
            fill=(255, 230, 120), font=font)
    for c, name in enumerate(CAT_LABELS):
        dr.text((8 + c * cell_w + 4, 30), name, fill=(180, 220, 255), font=small)
    for r in range(4):
        for c in range(5):
            i = r * 5 + c
            x = 8 + c * cell_w
            y = 48 + r * cell_h
            jp_im = render(jp_vram, jp_pal, *jp[i]).resize((strip_w, strip_h), Image.NEAREST)
            cn_im = render(cn_vram, cn_pal, *cn[i]).resize((strip_w, strip_h), Image.NEAREST)
            sheet.paste(jp_im, (x, y + 14))
            sheet.paste(cn_im, (x, y + 14 + strip_h + 2))
            dr.text((x + 2, y), RANK_LABELS[r], fill=(255, 230, 120), font=small)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"saved {args.out} {sheet.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
