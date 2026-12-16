#!/usr/bin/env python3
"""离线派生「冠军房间入口」存档：从 all_champion.sav 直读进 ChampionsRoom。

用途：无需点击/穿墙过四天王，读档即落在 EverGrandeCity_ChampionsRoom (16:4)
的入口 warp 位置 (6,12)，由地图 OnFrame 脚本自动触发大吾（冠军）战前剧情，
进而可采集冠军战→殿堂（Hall of Fame）大合照与宝可梦名显示。

原理（pokeruby 源码 + AXVJ 实测）：
  - CB2_ContinueSavedGame 用 SaveBlock1.location 选地图头，用 mapLayoutId
    (SB1+0x32) 选 MapLayout（GetMapLayout），并从 pos(SB1+0x00) 放主角。
  - 仅改 location 不改 mapLayoutId 会拿到旧地图布局；同时清空旧地图
    mapView(SB1+0x34..0x233)，避免 LoadSavedMapView 覆盖新图块。
  - SaveBlock2+0x09 specialSaveWarp 清零（原 all_champion 为 0，稳健复写）。
  - 重算相关扇区 checksum 并写回逻辑扇区对应物理扇区。

用法：
  python scripts/saves/derive_hof_champion_room.py \
      --src bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_champion.sav \
      --dst bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_hof_cr.sav
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "bot" / "tools"))
import savedit  # noqa: E402

SECTOR = savedit.SECTOR
FLASH_1M = savedit.FLASH_1M
SB1 = savedit.SB1_OFF

# 目标：EverGrandeCity_ChampionsRoom = map 16:4，layout id 116；
# 入口 warp 落点 (6,12)。
TARGET_GROUP, TARGET_NUM = 16, 4
TARGET_LAYOUT_ID = 116
TARGET_X, TARGET_Y = 6, 12


def put16(buf: bytearray, off: int, val: int) -> None:
    buf[off] = val & 0xFF
    buf[off + 1] = (val >> 8) & 0xFF


def derive(src: bytes) -> bytes:
    logical, where = savedit.rebuild(src)
    # SaveBlock2 specialSaveWarp = 0（避免读档被强制跳回上次恢复点）
    logical[0x09] = 0

    # SaveBlock1: pos / location / mapLayoutId / 清 mapView
    put16(logical, SB1 + 0x00, TARGET_X)
    put16(logical, SB1 + 0x02, TARGET_Y)
    logical[SB1 + 0x04] = TARGET_GROUP & 0xFF
    logical[SB1 + 0x05] = TARGET_NUM & 0xFF
    logical[SB1 + 0x06] = 0xFF          # location.warpId = -1
    logical[SB1 + 0x07] = 0x00
    put16(logical, SB1 + 0x08, TARGET_X)
    put16(logical, SB1 + 0x0A, TARGET_Y)
    put16(logical, SB1 + 0x32, TARGET_LAYOUT_ID)
    logical[SB1 + 0x34:SB1 + 0x234] = b"\x00" * 0x200

    out = bytearray(src[:FLASH_1M])
    for sid in range(32):
        if sid not in where:
            continue
        phys = where[sid]
        s = phys * SECTOR
        out[s:s + SECTOR] = logical[sid * SECTOR:(sid + 1) * SECTOR]
        ck = savedit.sector_checksum(bytes(out[s:s + SECTOR]))
        out[s + 0xFF6] = ck & 0xFF
        out[s + 0xFF7] = (ck >> 8) & 0xFF
    if len(src) > FLASH_1M:
        out += src[FLASH_1M:]
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_champion.sav"))
    ap.add_argument("--dst", default=str(ROOT / "bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_hof_cr.sav"))
    a = ap.parse_args()
    src = Path(a.src).read_bytes()
    dst = derive(src)
    Path(a.dst).write_bytes(dst)
    rc = savedit.verify(dst)
    print(f"[OK] {a.src} -> {a.dst} map={TARGET_GROUP}:{TARGET_NUM} "
          f"pos=({TARGET_X},{TARGET_Y}) layoutId={TARGET_LAYOUT_ID}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
