# -*- coding: utf-8 -*-
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档127: 生成 `dex_list_panel_map.bin`（BG1 清旧滚动条轨 col28、角 tile `0x0B→0x09`）与 `dex_list_highlight_map.bin`（BG3 `0x6D` 端盖 col27→col28，白框 +8px）。

"""图鉴列表面板加宽 2px：改写 BG1 map（Ruby 0x0837BA50 / Sapphire 0x0837BA48）。

实测（JP origin + US 美版汉化对照 + bot 帧 016）：
  - 图鉴列表加载：0x0837C0D4 tileset → 0x06000000；
                 0x0837BA50 BG1 map → 0x06006800（Sapphire 各 -8）。
  - JP 右框在 x234..235、滚动条轨在 x228..229；US 右框在 x238..239、
    滚动条轨在 x234..235（面板内部 x134..237，比 JP 宽 4px）。
  - 本工程最终采用 +2px 收窄版：面板内部 x134..235、右框 x236..237、
    外侧灰 x238..239，滚动条轨 x232..233；tileset 0x0A/0x0B 由
    scripts/tiles/dex_bg_tiles_from_cn.py 重建为 2px 版。
  - BG1 map 需与 US 布局相同的 18 个格子（角 tile 与旧滚动条轨列）：
      BG1 map (32x20 halfword)：
        (16, 1)  0x0C0B → 0x0C09   （左角 tile 槽）
        (16,18)  0x040B → 0x0409
        (28, y=2..17) 0x0009 → 0x0000（旧滚动条轨列清空）
  - 选中白色框在 BG3 map（Ruby 0x0837BBA0 / Sapphire 0x0837BB98，解压 0x500，
    原压 188B）；US 把右端盖 tile 0x6D 从 col27 移到 col28，白框宽 8px：
        (27, 9) 0x006D → 0x0002 ; (28, 9) 0x0003 → 0x006D
        (27,10) 0x086D → 0x0002 ; (28,10) 0x0003 → 0x086D
  - BG1 重压 332B / 原槽 335B；BG3 重压 188B / 原槽 188B；均原地写入不挪指针。
  - 同时校验 tileset 资产 ≤ 2648B（原槽 2654B 末尾 8B 留给 PokedexDexNum 跳板）。

输出（两游戏同内容）：
  configs/POKEMON_RUBY_AXVJ00/hook/assets/dex_list_panel_map.bin
  configs/POKEMON_SAPP_AXPJ00/hook/assets/dex_list_panel_map.bin
  configs/POKEMON_RUBY_AXVJ00/hook/assets/dex_list_highlight_map.bin
  configs/POKEMON_SAPP_AXPJ00/hook/assets/dex_list_highlight_map.bin
补丁：configs/*/hook/patches/pokedex.asm 的 DexListPanelMap_01 / DexListHighlight_01。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "util"))
import tiles_patcher as tp  # noqa: E402

RUBY_ROM = ROOT / "roms" / "origin" / "POKEMON_RUBY_AXVJ00.gba"
SAPP_ROM = ROOT / "roms" / "origin" / "POKEMON_SAPP_AXPJ00.gba"
MAP_ADDR_RUBY = 0x0837BA50
MAP_ADDR_SAPP = 0x0837BA48
SEL_ADDR_RUBY = 0x0837BBA0
SEL_ADDR_SAPP = 0x0837BB98
OUTS = [
    ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "hook" / "assets" / "dex_list_panel_map.bin",
    ROOT / "configs" / "POKEMON_SAPP_AXPJ00" / "hook" / "assets" / "dex_list_panel_map.bin",
]
SEL_OUTS = [
    ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "hook" / "assets" / "dex_list_highlight_map.bin",
    ROOT / "configs" / "POKEMON_SAPP_AXPJ00" / "hook" / "assets" / "dex_list_highlight_map.bin",
]

EDITS = [
    (16, 1, 0x0C0B, 0x0C09),
    (16, 18, 0x040B, 0x0409),
    *[(28, y, 0x0009, 0x0000) for y in range(2, 18)],
]
SEL_EDITS = [
    (27, 9, 0x006D, 0x0002),
    (28, 9, 0x0003, 0x006D),
    (27, 10, 0x086D, 0x0002),
    (28, 10, 0x0003, 0x086D),
]


def _load_map(rom: bytes, addr: int) -> tuple[bytearray, int]:
    off = addr - 0x08000000
    slot = tp.find_lz77_size(rom, off)
    raw = bytearray(tp.lz77_decompress(rom[off:off + slot], swap=True))
    if len(raw) != 0x500:
        raise SystemExit(f"map @0x{addr:08X} decompressed 0x{len(raw):X} != 0x500")
    return raw, slot


def main() -> int:
    ruby = RUBY_ROM.read_bytes()
    sapp = SAPP_ROM.read_bytes()
    raw, slot = _load_map(ruby, MAP_ADDR_RUBY)
    sraw, sslot = _load_map(sapp, MAP_ADDR_SAPP)
    if bytes(raw) != bytes(sraw):
        raise SystemExit("Ruby/Sapphire BG1 map differ; cannot share one asset")

    for x, y, old, new in EDITS:
        off = (y * 32 + x) * 2
        cur = int.from_bytes(raw[off:off + 2], "little")
        if cur != old:
            raise SystemExit(
                f"map ({x},{y}) expected 0x{old:04X}, got 0x{cur:04X}")
        raw[off:off + 2] = new.to_bytes(2, "little")

    comp = tp.lz77_compress(bytes(raw), swap=True)
    if len(comp) > slot or len(comp) > sslot:
        raise SystemExit(
            f"compressed {len(comp)}B > slot R={slot} S={sslot}")
    if tp.lz77_decompress(comp, swap=True) != bytes(raw):
        raise SystemExit("round-trip decompress mismatch")

    # BG3 选中白框 map（右端盖 0x6D 右移一格，白框 +8px）
    sraw, sslot2 = _load_map(ruby, SEL_ADDR_RUBY)
    ssraw, ssslot2 = _load_map(sapp, SEL_ADDR_SAPP)
    if bytes(sraw) != bytes(ssraw):
        raise SystemExit("Ruby/Sapphire BG3 map differ; cannot share one asset")
    for x, y, old, new in SEL_EDITS:
        off = (y * 32 + x) * 2
        cur = int.from_bytes(sraw[off:off + 2], "little")
        if cur != old:
            raise SystemExit(
                f"BG3 ({x},{y}) expected 0x{old:04X}, got 0x{cur:04X}")
        sraw[off:off + 2] = new.to_bytes(2, "little")
    scomp = tp.lz77_compress(bytes(sraw), swap=True)
    if len(scomp) > sslot2 or len(scomp) > ssslot2:
        raise SystemExit(
            f"BG3 compressed {len(scomp)}B > slot R={sslot2} S={ssslot2}")

    for out in OUTS:
        out.write_bytes(comp)
        print(f"[out] {out}")
    for out in SEL_OUTS:
        out.write_bytes(scomp)
        print(f"[out] {out}")
    tileset = OUTS[0].with_name("dex_tabs_tiles.bin").read_bytes()
    if len(tileset) > 2648:
        raise SystemExit(
            f"dex_tabs_tiles.bin {len(tileset)}B > 2648B (reserve 8B trampoline)")
    print(f"BG1 map edits={len(EDITS)} compressed={len(comp)}B / slot={slot}B")
    print(f"BG3 sel map edits={len(SEL_EDITS)} compressed={len(scomp)}B / slot={sslot2}B")
    print(f"tileset {len(tileset)}B <= 2648B (trampoline tail reserved)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
