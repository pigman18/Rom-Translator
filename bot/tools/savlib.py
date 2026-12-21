#!/usr/bin/env python3
"""bot/tools/savlib.py — Gen3 (RS/AXVJ) 存档解析：判定有效性 + 解出游戏内位置

── 为什么需要这个 ──────────────────────────────────────────────────────────
用户要求「搜索全工程日版 ruby 的存档，放置在 bot/scenes/{gameId}/saves 下，
并**加载查明位置进行命名**」。命名不能靠文件名猜，必须真的把存档解出来，
读出角色所在的地图与坐标，用它命名。

── 存档物理结构（GBA flash 1M = 128KB = 32 × 4KB 扇区）───────────────────
每个 4KB 扇区末尾 12 字节是 footer（扇区内偏移 0xFF4..0xFFF）：
    +0xFF4  u16  sector_id     0..31
    +0xFF6  u16  checksum
    +0xFF8  u32  signature     0x08012025  ← 魔数
    +0xFFC  u32  save_counter  同 id 多份时取最大者（回绕用有符号差比较）

逻辑存档 = 按 sector_id 升序拼接 32 个扇区（缺失填 0）：
    SaveBlock2      @ 0x00000   0x3D88   ← 玩家名、选项、图鉴
    SaveBlock1      @ 0x04000   0xF2C0   ← ★ 位置、坐标、队伍
    PokemonStorage  @ 0x14000   0x83D8

★ SaveBlock1 开头（pokeruby struct SaveBlock1）：
    +0x00 struct Coords16 pos   { s16 x; s16 y; }
    +0x04 struct WarpData location { s8 mapGroup; s8 mapNum; s8 warpId; s8 pad; }
  ⇒ 这两个字段就是「位置」。

── 用法 ────────────────────────────────────────────────────────────────────
    python bot/tools/savlib.py <file.sav> [...]        # 解析单个/多个
    python bot/tools/savlib.py --scan <dir>            # 递归扫描目录
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SECTOR = 4096
SIG = 0x08012025
FOOTER_OFF = 0xFF4
FLASH_1M = 131072            # 标准 128KB
RS_EXTRA = 16                # 部分工具多出的尾部 16 字节（RTC/元数据）

# ⚠ 扇区分配是**实证**出来的，不是照抄 Emerald/FRLG 的 0x4000 布局：
#   权威符号表 tools/Pokemon_GBA_Font_Patch/symbols/pokeruby/pokeruby.sym
#     02024ea4 g 00000890 gSaveBlock2      ← 大小 0x890，1 个扇区就够
#     02025734 g 00003ac0 gSaveBlock1      ← 大小 0x3AC0，需 4 个扇区
#   ⇒ SaveBlock2 占扇区 0，SaveBlock1 从**扇区 1**（logical 0x1000）开始。
#   反证：road.sav 在 0x1000 读出 pos=(68,7) loc=0:33，
#         0:33 正是美版地图表 gMapGroup_TownsAndRoutes 的 Route118，
#         与 road.sav 的身份吻合；而 0x4000 读出 loc=54:1 pad=0x56（垃圾）。
SB2_OFF, SB2_SIZE = 0x00000, 0x00890
SB1_OFF, SB1_SIZE = 0x01000, 0x3AC0
PS_OFF, PS_SIZE = 0x05000, 0x83D8


def u16(b, o): return b[o] | (b[o + 1] << 8)
def u32(b, o): return int.from_bytes(b[o:o + 4], "little")
def s8(b, o): return b[o] - 256 if b[o] > 127 else b[o]
def s16(b, o):
    v = u16(b, o)
    return v - 65536 if v > 32767 else v


# ── Gen3 字符集（日版/国际版通用的 0x00–0x5A 段）──────────────────────────
CHARMAP = {
    0x00: " ", 0xA1: "0", 0xA2: "1", 0xA3: "2", 0xA4: "3", 0xA5: "4",
    0xA6: "5", 0xA7: "6", 0xA8: "7", 0xA9: "8", 0xAA: "9",
    0xAB: "!", 0xAC: "?", 0xAD: ".", 0xAE: "-", 0xB0: "…", 0xB1: "“",
    0xB2: "”", 0xB3: "‘", 0xB4: "’", 0xB5: "♂", 0xB6: "♀", 0xB7: "$",
    0xB8: ",", 0xB9: "×", 0xBA: "/", 0xBB: "A", 0xBC: "B", 0xBD: "C",
    0xBE: "D", 0xBF: "E", 0xC0: "F", 0xC1: "G", 0xC2: "H", 0xC3: "I",
    0xC4: "J", 0xC5: "K", 0xC6: "L", 0xC7: "M", 0xC8: "N", 0xC9: "O",
    0xCA: "P", 0xCB: "Q", 0xCC: "R", 0xCD: "S", 0xCE: "T", 0xCF: "U",
    0xD0: "V", 0xD1: "W", 0xD2: "X", 0xD3: "Y", 0xD4: "Z", 0xD5: "a",
    0xD6: "b", 0xD7: "c", 0xD8: "d", 0xD9: "e", 0xDA: "f", 0xDB: "g",
    0xDC: "h", 0xDD: "i", 0xDE: "j", 0xDF: "k", 0xE0: "l", 0xE1: "m",
    0xE2: "n", 0xE3: "o", 0xE4: "p", 0xE5: "q", 0xE6: "r", 0xE7: "s",
    0xE8: "t", 0xE9: "u", 0xEA: "v", 0xEB: "w", 0xEC: "x", 0xED: "y",
    0xEE: "z", 0xFF: "",
}


def decode_name(b: bytes, n: int = 8) -> str:
    """解 Gen3 玩家名/宝可梦名（0xFF 终结）。"""
    out = []
    for i in range(n):
        c = b[i]
        if c == 0xFF:
            break
        out.append(CHARMAP.get(c, "?"))
    return "".join(out).strip()


# ── 地图名表（group:num -> 地名）──────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent.parent      # 仓库根
MAP_GROUPS = ROOT / "tools" / "pokeruby" / "data" / "maps" / "map_groups.json"
_MAPS: dict | None = None


def map_table() -> dict:
    """从 pokeruby 的 map_groups.json 建 {(group, num): name}。

    group 索引 = group_order 中的位置，num = 组内下标。
    ⚠ 这是**美版**的地图表；实测日版 AXVJ 的 group0 顺序一致
      （road.sav 读出 0:33 = Route118，与文件身份吻合），故可直接使用。
    """
    global _MAPS
    if _MAPS is not None:
        return _MAPS
    _MAPS = {}
    if not MAP_GROUPS.is_file():
        return _MAPS
    try:
        d = json.loads(MAP_GROUPS.read_text(encoding="utf-8"))
        for gi, gname in enumerate(d.get("group_order", [])):
            for mi, mname in enumerate(d.get(gname, [])):
                _MAPS[(gi, mi)] = mname
    except Exception:
        pass
    return _MAPS


def map_name(group: int, num: int) -> str:
    return map_table().get((group, num), f"unknown_{group}_{num}")


# ── 扇区重建 ────────────────────────────────────────────────────────────────
def rebuild(buf: bytes):
    """返回 (logical_128k|None, info)。logical 为 131072 字节或 None。"""
    if len(buf) < FLASH_1M:
        return None, {"error": f"too small: {len(buf)}"}

    # 尾部多出的 16 字节（部分工具写入）：前 128KB 才是存档体。
    # ⚠ 方向必须实证：savprobe 已证明 road.sav 的 32 个扇区 footer 全部
    #   对齐在 base%4096==0xFF4，故多出的字节在**尾**，取前 128KB。
    body = buf[:FLASH_1M]

    slots = {}          # sid -> (counter, sector_bytes)
    n_sig = 0
    for i in range(32):
        sec = body[i * SECTOR:(i + 1) * SECTOR]
        if len(sec) < SECTOR:
            break
        if u32(sec, FOOTER_OFF + 4) != SIG:
            continue
        n_sig += 1
        sid = u16(sec, FOOTER_OFF)
        cnt = u32(sec, FOOTER_OFF + 8)
        if sid > 31:
            continue
        prev = slots.get(sid)
        # counter 回绕：用有符号差比较（Gen3 官方判定）
        if prev is None or ((cnt - prev[0]) & 0xFFFFFFFF) < 0x80000000:
            slots[sid] = (cnt, sec)

    if n_sig < 8:
        return None, {"error": f"not a Gen3 save (signatures={n_sig}/32)",
                      "signatures": n_sig}

    logical = bytearray(FLASH_1M)
    for sid, (_, sec) in slots.items():
        logical[sid * SECTOR:(sid + 1) * SECTOR] = sec

    info = {
        "signatures": n_sig,
        "sectors_present": len(slots),
        "missing_sectors": sorted(set(range(32)) - set(slots)),
    }
    return bytes(logical), info


# ── 位置解析 ────────────────────────────────────────────────────────────────
def parse_position(logical: bytes) -> dict:
    sb1 = logical[SB1_OFF:SB1_OFF + SB1_SIZE]
    sb2 = logical[SB2_OFF:SB2_OFF + SB2_SIZE]

    x, y = s16(sb1, 0x00), s16(sb1, 0x02)
    map_group, map_num = s8(sb1, 0x04), s8(sb1, 0x05)
    warp_id = s8(sb1, 0x06)

    # continueGameWarp（读档后落点）在 location 之后
    cg_group, cg_num = s8(sb1, 0x0C), s8(sb1, 0x0D)

    name = decode_name(sb2, 8)

    return {
        "player_name": name,
        "mapGroup": map_group,
        "mapNum": map_num,
        "map_name": map_name(map_group, map_num),
        "warpId": warp_id,
        "x": x,
        "y": y,
        "continue_mapGroup": cg_group,
        "continue_mapNum": cg_num,
    }


def parse_file(p: Path) -> dict:
    out = {"path": str(p), "size": p.stat().st_size}
    try:
        buf = p.read_bytes()
    except Exception as e:
        out["ok"] = False
        out["error"] = f"read failed: {e}"
        return out

    logical, info = rebuild(buf)
    out.update(info)
    if logical is None:
        out["ok"] = False
        return out

    out["ok"] = True
    out["position"] = parse_position(logical)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--scan", action="store_true", help="递归扫描目录")
    ap.add_argument("--json", help="把结果写到该 JSON 文件")
    a = ap.parse_args()

    files = []
    for arg in a.paths:
        p = Path(arg)
        if p.is_dir() and a.scan:
            files.extend(sorted(p.rglob("*.sav")))
        elif p.is_file():
            files.append(p)

    results = []
    for f in files:
        r = parse_file(f)
        results.append(r)
        if r.get("ok"):
            pos = r["position"]
            print(f"[OK ] {f}")
            print(f"      name={pos['player_name']!r} "
                  f"map={pos['mapGroup']}:{pos['mapNum']}({pos['map_name']}) "
                  f"pos=({pos['x']},{pos['y']}) "
                  f"sectors={r['sectors_present']}/14")
        else:
            print(f"[-- ] {f}  {r.get('error', 'unknown')}")

    if a.json:
        Path(a.json).write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[savlib] 报告 -> {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
