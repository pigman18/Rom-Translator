#!/usr/bin/env python3
"""生成华丽大赛结果页标题条的中文 map/tile 资产（只读取证 + 写配置资产）。

来源（实测）：
- CN 参考 ROM 的 result 帧：
  work/POKEMON_RUBY_AXVJ00/bot/_probe_contest_full/20261214T021551_244113/translated/347.png
  （CN ROM SHA 84952cc9…；BG2 map 0x0600E000，row1/2 col3..23）
- JP 标题绘制：0x080BE9B0 从固定表 0x083A6CB0 等拷到 0x0600E000。
- CN 标题是 12px 字形流（不是单字 8px tile），所以直接复制 CN 的
  整条 BG2 标题 map（42 halfword）+ 被引用的 tile 数据（42 个唯一 tile）。

输出（configs/POKEMON_RUBY_AXVJ00/hook/assets/）：
- contest_header_cn_map.bin    row1/2 col3..23 的 42 个 halfword
- contest_header_cn_tiles.bin  唯一 tile 的 32B 数据（按 dest 顺序）
- contest_header_cn_dest.bin   唯一 tile 号（u16，按 dest 顺序）
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VRAM = (
    ROOT
    / "work/POKEMON_RUBY_AXVJ00/bot/_probe_contest_full"
    / "20261214T021551_244113/translated/347.vram.bin"
)
OUT = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"


def halfwords(vals: list[int]) -> bytes:
    return b"".join(struct.pack("<H", v) for v in vals)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vram", default=str(DEFAULT_VRAM))
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()

    vram = Path(args.vram).read_bytes()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # row1/2, col3..23 (21 entries each)
    entries = []
    for row in (1, 2):
        for col in range(3, 24):
            entries.append(struct.unpack_from("<H", vram, 0xE000 + row * 64 + col * 2)[0])

    # unique tiles in first-seen order
    dest: list[int] = []
    for e in entries:
        t = e & 0x3FF
        if t not in dest:
            dest.append(t)

    tiles = b"".join(vram[t * 32:(t + 1) * 32] for t in dest)

    (out / "contest_header_cn_map.bin").write_bytes(halfwords(entries))
    (out / "contest_header_cn_dest.bin").write_bytes(halfwords(dest))
    (out / "contest_header_cn_tiles.bin").write_bytes(tiles)

    print(f"vram={args.vram}")
    print(f"out={out}")
    print(f"  map={len(entries)} dest={len(dest)} tiles={len(tiles)}B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
