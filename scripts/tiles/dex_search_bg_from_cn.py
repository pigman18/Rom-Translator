# -*- coding: utf-8 -*-
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档115: 生成 CN 搜索界面 BG3 tileset（1573B，变更 93/128 tile）；JP 原槽 1417B 放不下，写入空闲间隙 `0x08EC7000`；tilemap/palette 与 JP 一致不改。

"""图鉴搜索界面 BG3 静态标签：JP 图块集替换为 CN 参考中文图块（2026-12-20）。

实测链路（JP ROM 反汇编 + bot 五件套分层）：
  - 0x0808E5F0 起 Task_LoadSearchMenu 加载搜索界面：
      0x0808E664 字面量 = 0x08387B14（gPokedexMenuSearch_Gfx，lz77_swap，解压 0x1000，
      128 个 4bpp tile）→ LZ77UnCompVram 到 0x06000000（BG3 char base 0）；
      0x0808E668 字面量 = 0x083880A0（tilemap，解压 0x500）→ 0x06007800；
      0x0808E670 字面量 = 0x08387A96（palette）。
  - 分层结论（render_layers.py，帧 search_type_sel）：DISPCNT=0x1C40，
    BG2=动态文字（文本引擎），BG3=静态菜单（红/绿胶囊标签与白框），OAM 0 个；
    因此是 **BG tile**，不是 sprite。
  - CN 参考 ROM `宝可梦红宝石美版汉化.gba` 的搜索界面 BG3 tileset 为同一 tile 编号
    布局（tilemap 忽略选中高亮 palette 位后逐字节一致），CN tileset 压缩流在
    file 0x6B4840（lz77_swap，解压 0x1000）。

JP 原 gfx 槽 1417B；CN 流 1573B 放不下原槽，放到 16MB 布局表区前的空闲间隙
0x08EC7000..0x08EC8000（0x1000 B），并改 0x0808E664 字面量指向新址。
tilemap / palette 不改（CN/JP BG palette bank0..5 逐字节一致）。

输出：configs/POKEMON_RUBY_AXVJ00/hook/assets/dex_search_tiles.lz77
补丁：configs/POKEMON_RUBY_AXVJ00/hook/patches/dex_search_bg.asm
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "util"))
import tiles_patcher as tp  # noqa: E402

JP_ROM = ROOT / "roms" / "origin" / "POKEMON_RUBY_AXVJ00.gba"
CN_ROM = ROOT / "roms" / "translated" / "宝可梦红宝石美版汉化.gba"
OUT = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "hook" / "assets" / "dex_search_tiles.lz77"

JP_GFX = 0x08387B14
JP_GFX_LITERAL = 0x0808E664      # file 0x8E664
CN_GFX = 0x086B4840              # file 0x6B4840
NEW_BUS = 0x08EC7000             # file 0xEC7000, 0xEC7000..0xEC8000 空闲间隙
NEW_SLOT = 0x1000


def main() -> int:
    jp = JP_ROM.read_bytes()
    cn = CN_ROM.read_bytes()
    lit = struct.unpack_from("<I", jp, JP_GFX_LITERAL - 0x08000000)[0]
    if lit != JP_GFX:
        raise SystemExit(f"JP literal mismatch: 0x{lit:08X} != 0x{JP_GFX:08X}")
    jp_dec = tp.lz77_decompress(jp[JP_GFX - 0x08000000:], swap=True)
    if len(jp_dec) != 0x1000:
        raise SystemExit(f"JP gfx decompressed len 0x{len(jp_dec):X} != 0x1000")
    cn_off = CN_GFX - 0x08000000
    cn_stream = cn[cn_off:cn_off + tp.find_lz77_size(cn, cn_off)]
    cn_dec = tp.lz77_decompress(cn_stream, swap=True)
    if len(cn_dec) != 0x1000:
        raise SystemExit(f"CN gfx decompressed len 0x{len(cn_dec):X} != 0x1000")
    if len(cn_stream) > NEW_SLOT:
        raise SystemExit(f"CN gfx stream {len(cn_stream)}B > free gap {NEW_SLOT}B")
    diff = [t for t in range(128) if jp_dec[t * 32:(t + 1) * 32] != cn_dec[t * 32:(t + 1) * 32]]
    print(f"JP gfx decompressed 0x1000, CN stream {len(cn_stream)}B -> 0x{NEW_BUS:08X}")
    print(f"changed tiles: {len(diff)} ({' '.join(f'{t:02X}' for t in diff)})")
    OUT.write_bytes(cn_stream)
    print(f"[out] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
