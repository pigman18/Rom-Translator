#!/usr/bin/env python3
"""从 CN 参考帧生成华丽大赛出招菜单静态资产：

1) BG 固定图块：`configs/POKEMON_RUBY_AXVJ00/hook/assets/contest_misc_cn.lz`
   - JP `gContestMiscGfx` 压缩块 @0x08694BC4（lz77_swap，原 2965B，解压 0x2000）
   - CN 帧 VRAM 与解压数据逐 tile 比较，只替换不同的 74 个 tile
     （5 类分类名 / アピール / ほうがい 等），重新 lz77_swap 压缩
   - 新块 2726B < 原槽 2965B，由 patches/contest_misc_cn.asm 原地注入

2) OBJ sprite：`configs/POKEMON_RUBY_AXVJ00/tiles/0x087E6344_00.png`
   - 兴奋槽位图（64x32，4bpp，32 tile）；JP 原图 @0x087E6344，
     指针 @0x0839EFCC（gUnknown_083CA46C.data），调色板 @0x087E64F0（32B）
   - 从 CN 帧 OAM 找到 64x32 sprite（palette bank 6，tile 0x3d），
     复制 0x400B 位图索引，用 JP 调色板（与 CN bank 6 逐字节相同）编码成 PNG
   - meta 由 tiles_patcher export --preset contest_applause 生成；
     导入走流水线 tiles 阶段，超槽时由 tiles_patcher 自动重定位并改指针

输入（均实测）：
- JP ROM：roms/origin/POKEMON_RUBY_AXVJ00.gba
- CN 参考帧：--cn-run 指定的 translated/ 目录（含 058.{vram,oam}.bin）
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from util.tiles_patcher import lz77_decompress, lz77_compress  # noqa: E402

ROM = ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba"
MISC_LZ_OFF = 0x694BC4
APPLAUSE_ADDR = 0x087E6344
APPLAUSE_PAL_ADDR = 0x087E64F0
APPLAUSE_PAL_SIZE = 32
ASSETS = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets"
TILES = ROOT / "configs/POKEMON_RUBY_AXVJ00/tiles"
SPRITE_PNG = TILES / f"0x{APPLAUSE_ADDR:08X}_00.png"


def gba_palette_to_rgba(pal_bytes: bytes) -> list[tuple[int, int, int]]:
    colors = []
    for i in range(len(pal_bytes) // 2):
        v = struct.unpack_from("<H", pal_bytes, i * 2)[0]
        colors.append(((v & 31) << 3, ((v >> 5) & 31) << 3, ((v >> 10) & 31) << 3))
    return colors


def raw_4bpp_to_png(raw: bytes, width: int, height: int,
                    colors: list[tuple[int, int, int]]) -> Image.Image:
    assert len(raw) == width * height // 2
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    for ty in range(0, height, 8):
        for tx in range(0, width, 8):
            tile_idx = (ty // 8) * (width // 8) + tx // 8
            base = tile_idx * 32
            for row in range(8):
                for col in range(0, 8, 2):
                    b = raw[base + row * 4 + col // 2]
                    for k, idx in enumerate((b & 0xF, (b >> 4) & 0xF)):
                        if idx == 0:
                            rgba = (0, 0, 0, 0)
                        else:
                            r, g, b_ = colors[idx]
                            rgba = (r, g, b_, 255)
                        px[tx + col + k, ty + row] = rgba
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cn-run", type=Path, required=True,
                    help="CN 参考采集 translated/ 目录（需含 058.vram.bin / 058.oam.bin）")
    args = ap.parse_args()

    rom = ROM.read_bytes()
    dec = bytearray(lz77_decompress(rom[MISC_LZ_OFF:], swap=True))
    assert len(dec) == 0x2000
    vram = (args.cn_run / "058.vram.bin").read_bytes()

    diff = [t for t in range(256)
            if dec[t * 32:(t + 1) * 32] != vram[t * 32:(t + 1) * 32]]
    print(f"misc diff tiles ({len(diff)}): {diff}")
    for t in diff:
        dec[t * 32:(t + 1) * 32] = vram[t * 32:(t + 1) * 32]
    comp = lz77_compress(bytes(dec), swap=True)
    print(f"contest_misc_cn.lz = {len(comp)}B (original 2965B)")
    if len(comp) > 2965:
        raise SystemExit("compressed misc larger than original block")
    (ASSETS / "contest_misc_cn.lz").write_bytes(comp)

    # CN applause OAM bitmap: frame058 OAM sprite shape1 size3 pal6 tile0x3d
    oam = (args.cn_run / "058.oam.bin").read_bytes()
    tile = None
    for i in range(128):
        a0, a1, a2, _ = struct.unpack_from("<HHHH", oam, i * 8)
        if ((a0 >> 14) & 3) == 1 and ((a1 >> 14) & 3) == 3 and ((a2 >> 12) & 0xF) == 6:
            tile = a2 & 0x3FF
            print(f"CN applause sprite idx={i} x={a1 & 0x1FF} y={a0 & 0xFF} tile=0x{tile:x}")
            break
    if tile is None:
        raise SystemExit("CN applause sprite not found")
    bmp = vram[0x10000 + tile * 32:0x10000 + tile * 32 + 0x400]
    pal_off = APPLAUSE_PAL_ADDR - 0x08000000
    pal = gba_palette_to_rgba(rom[pal_off:pal_off + APPLAUSE_PAL_SIZE])
    img = raw_4bpp_to_png(bmp, 64, 32, pal)
    SPRITE_PNG.parent.mkdir(parents=True, exist_ok=True)
    img.save(SPRITE_PNG)
    print(f"wrote {ASSETS / 'contest_misc_cn.lz'}")
    print(f"wrote {SPRITE_PNG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
