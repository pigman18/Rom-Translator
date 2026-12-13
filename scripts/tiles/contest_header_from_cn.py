#!/usr/bin/env python3
"""生成华丽大赛结果页标题条 20 组（4 等级 × 5 类别）中文资产。

来源（实测）：
- CN ROM `0x08E964B8` = `graphics/contest/contest_words.bin`（512B，8 行 × 32 tile）。
  US 源码 `de_sub_80C39A8` / `de_sub_80C3A84` 给出源行/列：
    rank normal (0,0,9) / super (0,9,8) / hyper (0,17,8) / master (2,0,9)
    category cool (2,17,10) / beauty (4,0,11) / cute (4,11,10) /
             smart (4,21,10) / tough (6,0,10)
- CN 实帧（`_probe_contest_full` CN 参考结果页）的 VRAM/pal：
  BG2 map 0x0600E000，标题行 1/2。
- 实测：CN 表 + 上述源坐标合成的 Normal/Cool 前 21 项与 CN 实帧逐项相同；
  JP 表（0x083A6CB0 / 0x083A6D50 / 0x083A6DB4）同法复现 JP 实帧。

输出（configs/POKEMON_RUBY_AXVJ00/hook/assets/）：
- contest_header_cn_maps.bin      20 × 48 halfword（24 列 × 2 行）
- contest_header_cn_map_ptrs.bin  20 × u32，指向 0x09FF1000 + i*96
- contest_header_cn_tiles.bin     所有 map 引用的唯一 tile（32B/个）
- contest_header_cn_dest.bin      唯一 tile 号（u16）
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CN_ROM = ROOT / "roms/translated/宝可梦红宝石美版汉化.gba"
DEFAULT_VRAM = (
    ROOT
    / "work/POKEMON_RUBY_AXVJ00/bot/_probe_contest_full"
    / "20261214T021551_244113/translated/347.vram.bin"
)
OUT = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"

MAP_BASE = 0x09FF1000
MAP_SIZE = 48 * 2
RANK_SRC = [(0, 0, 9), (0, 9, 8), (0, 17, 8), (2, 0, 9)]
CAT_SRC = [(2, 17, 10), (4, 0, 11), (4, 11, 10), (4, 21, 10), (6, 0, 10)]


def halfwords(vals: list[int]) -> bytes:
    return b"".join(struct.pack("<H", v) for v in vals)


def words(vals: list[int]) -> bytes:
    return b"".join(struct.pack("<I", v) for v in vals)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(DEFAULT_CN_ROM))
    ap.add_argument("--vram", default=str(DEFAULT_VRAM))
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()

    rom = Path(args.rom).read_bytes()
    vram = Path(args.vram).read_bytes()
    table = rom[0xE964B8:0xE964B8 + 512]

    def tw(row: int, col: int) -> int:
        return struct.unpack_from("<H", table, (row * 32 + col) * 2)[0]

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    maps: list[int] = []
    for r in range(4):
        rr, rc, rw = RANK_SRC[r]
        for c in range(5):
            cr, cc, cw = CAT_SRC[c]
            row1 = ([0xA0, 0xA1]
                    + [tw(rr, rc + i) for i in range(rw)] + [0x10] * (9 - rw)
                    + [tw(cr, cc + i) for i in range(cw)] + [0x10] * (11 - cw))
            row2 = ([0xB0, 0xB1]
                    + [tw(rr + 1, rc + i) for i in range(rw)] + [0x10] * (9 - rw)
                    + [tw(cr + 1, cc + i) for i in range(cw)] + [0x10] * (11 - cw))
            row1 += [0x10] * (24 - len(row1))
            row2 += [0x10] * (24 - len(row2))
            maps.extend(row1)
            maps.extend(row2)

    dest: list[int] = []
    for e in maps:
        t = e & 0x3FF
        if t not in dest:
            dest.append(t)
    tiles = b"".join(vram[t * 32:(t + 1) * 32] for t in dest)
    ptrs = [MAP_BASE + i * MAP_SIZE for i in range(20)]

    (out / "contest_header_cn_maps.bin").write_bytes(halfwords(maps))
    (out / "contest_header_cn_map_ptrs.bin").write_bytes(words(ptrs))
    (out / "contest_header_cn_dest.bin").write_bytes(halfwords(dest))
    (out / "contest_header_cn_tiles.bin").write_bytes(tiles)

    print(f"rom={args.rom}")
    print(f"vram={args.vram}")
    print(f"out={out}")
    print(f"  maps={len(maps)//48} entries={len(maps)} "
          f"unique_tiles={len(dest)} tiles={len(tiles)}B")
    print("  dest=" + " ".join(hex(t) for t in dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
