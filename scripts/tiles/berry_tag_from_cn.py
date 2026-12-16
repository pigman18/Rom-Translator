#!/usr/bin/env python3
"""从 CN 参考 ROM 提取树果标签（きのみのタグ）静态 BG 资产。

实测地址（JP / CN 均为 lz77_swap 压缩流；LZ 头 0x10 后为解压长度）：
- JP 树果标签初始化（0x08140FD0 状态机）：
    gBerryCheck_Gfx      @ 0x087F34F4（解压 0xB40）→ VRAM+0x0000
    berry_tag map (BG1)  @ 0x087F39B8（解压 0x800）→ VRAM+0x2800
    berry_tag_title (BG2)@ 0x087F3B4C（解压 0x800）→ VRAM+0x3000
    palette              @ 0x087F3910（解压 0xC0）
- CN 参考 ROM（美版汉化）：
    gfx                  @ 0x08E783FC（解压 0xC00，含中文字形）
    BG1 map              @ 0x08E788E4（解压 0x800；辣/涩/甜/苦/酸）
    BG2 map              @ 0x08E78A84（解压 0x800；标题「树果标签」）
    palette              @ 0x08E7883C（解压 0xC0；与 JP 逐字节相同）

输出（configs/POKEMON_RUBY_AXVJ00/hook/assets/）：
- berry_tag_cn_gfx.lz   CN gfx 重压（swap）
- berry_tag_cn_bg1.lz   CN BG1 map 重压（swap）
- berry_tag_cn_bg2.lz   CN BG2 map 重压（swap）
由 patches/berry_tag_cn.asm 注入扩展区并改 JP 初始化函数 3 处字面量指针。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from util.tiles_patcher import lz77_compress, lz77_decompress  # noqa: E402

DEFAULT_CN_ROM = ROOT / "roms/translated/宝可梦红宝石美版汉化.gba"
DEFAULT_JP_ROM = ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba"
OUT = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"

CN_GFX = 0xE783FC
CN_BG1 = 0xE788E4
CN_BG2 = 0xE78A84
CN_PAL = 0xE7883C
JP_PAL = 0x7F3910


def stream(rom: bytes, off: int) -> bytes:
    return lz77_decompress(rom[off:off + 0x4000], swap=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(DEFAULT_CN_ROM))
    ap.add_argument("--jp-rom", default=str(DEFAULT_JP_ROM))
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()

    cn = Path(args.rom).read_bytes()
    jp = Path(args.jp_rom).read_bytes()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    jp_pal = stream(jp, JP_PAL)
    cn_pal = stream(cn, CN_PAL)
    if jp_pal != cn_pal:
        raise SystemExit("JP/CN palette differs; 需先做调色板映射")
    print(f"palette identical ({len(jp_pal)}B)")

    specs = [
        ("berry_tag_cn_gfx.lz", CN_GFX, 0xC00),
        ("berry_tag_cn_bg1.lz", CN_BG1, 0x800),
        ("berry_tag_cn_bg2.lz", CN_BG2, 0x800),
    ]
    for name, off, expect_len in specs:
        dec = stream(cn, off)
        if len(dec) != expect_len:
            raise SystemExit(f"{name}: 解压长度 {len(dec):#x} != {expect_len:#x}")
        comp = lz77_compress(dec, swap=True)
        if lz77_decompress(comp, swap=True) != dec:
            raise SystemExit(f"{name}: 重压往返不一致")
        (out / name).write_bytes(comp)
        print(f"{name}: decomp={len(dec)}B comp={len(comp)}B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
