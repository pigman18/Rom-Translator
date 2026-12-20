#!/usr/bin/env python3
"""为训练家卡背面补齐全部显示统计字段（基于 all 存档派生/就地修改）。

训练家卡背面各行的显示条件（pokeruby + JP 反汇编核对）：
  - 名人堂：已由 all 存档满足（GAME_STAT_ENTERED_HOF != 0，HOF 时间 4:26:57）
  - 连线对战：GAME_STAT_LINK_BATTLE_WINS / LOSSES 任一非 0
  - 交换：GAME_STAT_POKEMON_TRADES 非 0
  - 宝可方块：GAME_STAT_POKEBLOCKS_WITH_FRIENDS 非 0
  - 华丽大赛：GAME_STAT_WON_LINK_CONTEST 非 0
  - 对战塔：SaveBlock2 battleTower.totalBattleTowerWins / bestBattleTowerWinStreak 任一非 0

本脚本只改 SaveBlock2（chunk0）与 SaveBlock1 的 gameStats（chunk2），
不触碰宝可梦存储/殿堂/图鉴/flags；写回时重算对应扇区 checksum。

用法：
  python scripts/saves/set_trainer_card_back_all.py \
      --src roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav \
      --dst bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_trainer_card.sav
  原地修改：
  python scripts/saves/set_trainer_card_back_all.py --src X.sav --dst X.sav
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bot" / "tools"))
import savedit  # noqa: E402

SECTOR = savedit.SECTOR
FOOTER = savedit.FOOTER
FLASH_1M = savedit.FLASH_1M

# SaveBlock2 字段（chunk0，逻辑扇区0）
O_BT_WINS = 0x570
O_BT_STREAK = 0x572

# SaveBlock1 字段（chunk2: SaveBlock1 0xF80..0x1EFF，逻辑扇区2）
CHUNK2_START = 0xF80
CHUNK2_LOGICAL = 2 * SECTOR

# gameStats 索引 -> (名称, 建议值)
GAME_STATS = {
    21: ("trades", 8),                 # GAME_STAT_POKEMON_TRADES
    23: ("link_wins", 12),             # GAME_STAT_LINK_BATTLE_WINS
    24: ("link_losses", 3),            # GAME_STAT_LINK_BATTLE_LOSSES
    34: ("pokeblocks", 15),            # GAME_STAT_POKEBLOCKS_WITH_FRIENDS
    35: ("contests_won", 3),           # GAME_STAT_WON_LINK_CONTEST
}
O_GAME_STATS = 0x1540


def put_u16(buf: bytearray, off: int, val: int) -> None:
    buf[off:off + 2] = (val & 0xFFFF).to_bytes(2, "little")


def put_u32(buf: bytearray, off: int, val: int) -> None:
    buf[off:off + 4] = (val & 0xFFFFFFFF).to_bytes(4, "little")


def chunk2_addr(sb1_off: int) -> int:
    if not (CHUNK2_START <= sb1_off < 0x1F00):
        raise ValueError(f"offset 0x{sb1_off:X} not in SaveBlock1 chunk2")
    return CHUNK2_LOGICAL + (sb1_off - CHUNK2_START)


def patch(src: bytes) -> tuple[bytes, dict]:
    logical, where = savedit.rebuild(src)
    old = {
        "bt_wins": savedit.u16(logical, O_BT_WINS),
        "bt_streak": savedit.u16(logical, O_BT_STREAK),
    }
    for idx, (name, _) in GAME_STATS.items():
        off = chunk2_addr(O_GAME_STATS + idx * 4)
        old[name] = savedit.u32(logical, off)

    # SaveBlock2 battle tower 统计：wins=35；streak=7（非 0 显示对战塔行，
    # 且 <=49 不改变当前 2 星卡片配色）
    put_u16(logical, O_BT_WINS, 35)
    put_u16(logical, O_BT_STREAK, 7)

    for idx, (_, val) in GAME_STATS.items():
        put_u32(logical, chunk2_addr(O_GAME_STATS + idx * 4), val)

    # 只写回被修改的逻辑扇区 0（SB2）与 2（SB1 chunk2）
    out = bytearray(src[:FLASH_1M])
    for sid in (0, 2):
        if sid not in where:
            raise RuntimeError(f"logical sector {sid} missing")
        phys = where[sid]
        start = phys * SECTOR
        out[start:start + SECTOR] = logical[sid * SECTOR:(sid + 1) * SECTOR]
        ck = savedit.sector_checksum(bytes(out[start:start + SECTOR]))
        out[start + FOOTER + 2] = ck & 0xFF
        out[start + FOOTER + 3] = (ck >> 8) & 0xFF
    if len(src) > FLASH_1M:
        out += src[FLASH_1M:]

    new = {
        "bt_wins": 35,
        "bt_streak": 7,
        **{name: val for _, (name, val) in GAME_STATS.items()},
    }
    return bytes(out), {"old": old, "new": new, "where": {k: where[k] for k in (0, 2)}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav"))
    ap.add_argument("--dst", default=str(ROOT / "bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_trainer_card.sav"))
    a = ap.parse_args()
    src = Path(a.src).read_bytes()
    out, info = patch(src)
    Path(a.dst).write_bytes(out)
    print(f"[old] {info['old']}")
    print(f"[new] {info['new']}")
    rc = savedit.verify(out)
    print(f"[out] {a.dst} ({len(out)}B) verify_rc={rc}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
