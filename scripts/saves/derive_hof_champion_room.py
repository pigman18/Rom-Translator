#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档96-学习招式状态贴图花屏与派生冠军房间紫色地板修复-20261216: # SaveBlock1.mapView 不能清零：原版 SavedMapViewIsEmpty 越界读会误判非空，LoadSavedMapView 用零值覆盖 gBackupMapData 造成紫色地板。
# 文档96-学习招式状态贴图花屏与派生冠军房间紫色地板修复-20261216: # 必须写入目标地图在 pos 附近的有效 14x15 mapView 窗口并重算扇区校验。

"""离线派生「冠军房间入口」存档：从 all_champion.sav 直读进 ChampionsRoom。

用途：无需点击/穿墙过四天王，读档即落在 EverGrandeCity_ChampionsRoom (16:4)
的入口 warp 位置 (6,12)，由地图 OnFrame 脚本自动触发大吾（冠军）战前剧情，
进而可采集冠军战→殿堂（Hall of Fame）大合照与宝可梦名显示。

原理（pokeruby 源码 + AXVJ 实测）：
  - CB2_ContinueSavedGame 用 SaveBlock1.location 选地图头，用 mapLayoutId
    (SB1+0x32) 选 MapLayout（GetMapLayout），并从 pos(SB1+0x00) 放主角。
  - 仅改 location 不改 mapLayoutId 会拿到旧地图布局；mapView(SB1+0x34..0x233)
    不能清零：原版 SavedMapViewIsEmpty 有越界循环 bug（读 0x200 个 u16，越过
    mapView 读到 party 数据 ⇒ 判成非空），会把清零的 mapView 覆盖回地图网格，
    造成房间地板整块被 0 metatile 替换（贴图花屏/纯洋红）。必须写入目标地图
    在目标位置的真实 14×15 mapView 窗口（与 SaveMapView 同坐标口径）。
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

# EverGrandeCity_ChampionsRoom 13×13 blockdata（u16 LE，与 origin 运行态
# gBackupMapData 逐 u16 一致；用于构造目标位置的有效 mapView 窗口）。
MAP_W, MAP_H = 13, 13
MAP_OFFSET = 7
VIEW_W, VIEW_H = 15, 14          # fieldmap.c MAP_OFFSET_W / MAP_OFFSET_H
CHAMPIONS_ROOM_MAP_HEX = (
    "0104e806e906ea06ea06ea06eb06ea06ea06ea06ee06ef060104"
    "e806e906f106f206f2061d071e071f07f206f206f606ee06ef06"
    "e906f106f906fa06fa06250726072707fa06fa06fe06f606ee06"
    "f106f9060107020702073e33da323f33020702070607fe06f606"
    "f906010709070a070b33e132e232e2320b330d070e070607fe06"
    "010709071107123313331333133313331333153316070e070607"
    "0907f006043313331333133313331333133313330533f7060e07"
    "f006f806043313331333133313331333133313330533ff06f706"
    "f806000718071933133313331333133313331b331c070707ff06"
    "0c0708072007210722332233223322332233230724070f071407"
    "f406ec06280729072a072d332e332f332a072b072c07ed06f506"
    "fc06f4063c0731073207353336333733320733073d07f506fd06"
    "0104fc0638073907320735333633373332073a073b07fd060104"
)


def build_map_view(pos_x: int, pos_y: int) -> bytes:
    """按 SaveMapView 的 14×15 窗口口径，构造目标地图当前位置的 mapView。

    gBackupMapData 宽 = 地图宽 + 15，高 = 地图高 + 14；地图 blockdata 放在
    (row=7, col=7)，其余填 MAPGRID_UNDEFINED(0x03FF)。SaveMapView 从
    gBackupMapData[width*nx + ny]（x=pos_x..pos_x+14, y=pos_y..pos_y+13）
    抄 14×15 个 u16 到 mapView；LoadSavedMapView 原样写回（无副作用）。
    """
    map_bin = bytes.fromhex(CHAMPIONS_ROOM_MAP_HEX)
    assert len(map_bin) == MAP_W * MAP_H * 2
    width, height = MAP_W + VIEW_W, MAP_H + VIEW_H
    grid = [0x03FF] * (width * height)
    for ry in range(MAP_H):
        for rx in range(MAP_W):
            off = (ry * MAP_W + rx) * 2
            grid[(MAP_OFFSET + ry) * width + MAP_OFFSET + rx] = int.from_bytes(
                map_bin[off:off + 2], "little")
    out = bytearray()
    for ny in range(pos_y, pos_y + VIEW_H):
        for nx in range(pos_x, pos_x + VIEW_W):
            out += grid[ny * width + nx].to_bytes(2, "little")
    assert len(out) == VIEW_W * VIEW_H * 2
    return bytes(out)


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
    map_view = build_map_view(TARGET_X, TARGET_Y)
    logical[SB1 + 0x34:SB1 + 0x34 + len(map_view)] = map_view
    logical[SB1 + 0x34 + len(map_view):SB1 + 0x234] = b"\x00" * (0x200 - len(map_view))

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
