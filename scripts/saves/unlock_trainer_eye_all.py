#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档121: 仅对 69 个 trainer flag（`0x500+id`：56 普通 + 13 馆主/四天王/冠军）置位；只写回逻辑扇区 2 并重算 checksum，不改其它 flags/宝可梦/位置。

"""解锁训练家之眼全部 69 名训练家（56 普通训练家 + 13 道馆馆主/四天王/冠军）。

原理（pokeruby + JP 存档实测）：
  - 训练家之眼列表由 trainers_eye.c::sub_80F6C20 每次进入时按“是否已战斗过”
    标志重建：
      * 56 个 gTrainerEyeTrainers 条目检查 opponentIDs[0]；
      * 13 个 sGymLeaderTrainersEye 条目检查对应道馆/四天王/冠军 trainer id。
  - HasTrainerAlreadyBeenFought(id) = FlagGet(TRAINER_FLAG_START + id)，
    TRAINER_FLAG_START=0x500；flag 位图在 SaveBlock1+0x1220（flags[288]），
    flag id 的字节/位为 flags[id>>3] bit (id&7)。
  - JP Ruby SaveBlock1 分块保存：SB1 0xF80..0x1EFF 位于逻辑扇区 2
    （logical 0x2000 + off - 0xF80）；flags 0x1220..0x1340 全在该扇区。
  - 只置位这 69 个 trainer flag，不改其他 flags / 宝可梦 / 地图数据，写回时
    重算逻辑扇区 2 的 checksum。

用法：
  python scripts/saves/unlock_trainer_eye_all.py \
      --src roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav \
      --dst roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav
  python scripts/saves/unlock_trainer_eye_all.py \
      --src bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_nav_te.sav \
      --dst bot/scenes/POKEMON_RUBY_AXVJ00/saves/all_nav_te.sav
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

# tools/pokeruby/src/battle_setup.c::gTrainerEyeTrainers[56] 的 opponentIDs[0]
EYE_FIRST_IDS = [
    37, 44, 57, 64, 687, 94, 78, 108, 114, 127, 136, 143, 155, 183,
    196, 206, 216, 681, 226, 238, 249, 254, 280, 273, 287, 302, 293,
    307, 313, 318, 339, 358, 353, 376, 386, 369, 364, 392, 406, 419,
    427, 434, 449, 474, 481, 492, 512, 545, 538, 559, 552, 604, 621,
    627, 642, 657,
]
# tools/pokeruby/src/trainers_eye.c::sGymLeaderTrainersEye[13]（顺序同源码）
LEADER_IDS = [265, 266, 267, 268, 269, 270, 271, 272, 261, 262, 263, 264, 335]
ALL_IDS = EYE_FIRST_IDS + LEADER_IDS
assert len(EYE_FIRST_IDS) == 56 and len(LEADER_IDS) == 13 and len(ALL_IDS) == 69

TRAINER_FLAG_START = 0x500
SB1_FLAGS_OFF = 0x1220
CHUNK2_START = 0xF80
CHUNK2_LOGICAL = 2 * SECTOR


def sb1_to_logical(sb1_off: int) -> int:
    if sb1_off < 0xF80:
        return 0x1000 + sb1_off
    if sb1_off < 0x1F00:
        return 0x2000 + (sb1_off - 0xF80)
    if sb1_off < 0x2E80:
        return 0x3000 + (sb1_off - 0x1F00)
    return 0x4000 + (sb1_off - 0x2E80)


def flag_offset_in_flags(opponent_id: int) -> tuple[int, int]:
    fid = TRAINER_FLAG_START + opponent_id
    return fid >> 3, fid & 7


def count_unlocked(logical: bytes) -> int:
    base = sb1_to_logical(SB1_FLAGS_OFF)
    n = 0
    for tid in ALL_IDS:
        bidx, bit = flag_offset_in_flags(tid)
        if (logical[base + bidx] >> bit) & 1:
            n += 1
    return n


def patch(src: bytes) -> tuple[bytes, dict]:
    logical, where = savedit.rebuild(src)
    base = sb1_to_logical(SB1_FLAGS_OFF)
    old_count = count_unlocked(logical)
    if 2 not in where:
        raise RuntimeError("逻辑扇区 2 缺失，无法写回 SaveBlock1 flags")

    # flags[0..0x120) 全部在逻辑扇区 2（0x2000..0x2FFF）内，逐一置位。
    for tid in ALL_IDS:
        bidx, bit = flag_offset_in_flags(tid)
        logical[base + bidx] |= (1 << bit)

    new_count = count_unlocked(logical)
    out = bytearray(src[:FLASH_1M])
    phys = where[2]
    start = phys * SECTOR
    out[start:start + SECTOR] = logical[2 * SECTOR:3 * SECTOR]
    ck = savedit.sector_checksum(bytes(out[start:start + SECTOR]))
    out[start + FOOTER + 2] = ck & 0xFF
    out[start + FOOTER + 3] = (ck >> 8) & 0xFF
    if len(src) > FLASH_1M:
        out += src[FLASH_1M:]
    return bytes(out), {
        "old_count": old_count,
        "new_count": new_count,
        "total": len(ALL_IDS),
        "physical_sector": phys,
        "checksum": ck,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav"))
    ap.add_argument("--dst", default="")
    a = ap.parse_args()
    dst = Path(a.dst or a.src)
    src = Path(a.src).read_bytes()
    out, info = patch(src)
    dst.write_bytes(out)
    print(f"[unlock] {a.src} -> {dst}")
    print(f"  训练家之眼: {info['old_count']}/{info['total']} -> {info['new_count']}/{info['total']}")
    print(f"  写回逻辑扇区2（物理{info['physical_sector']}）checksum={info['checksum']:04X}")
    rc = savedit.verify(out)
    print(f"  verify_rc={rc}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
