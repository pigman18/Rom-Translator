#!/usr/bin/env python3
"""把 donor 存档队伍里某一只（默认 0 号位）原样复制到 base 存档指定槽位。

用途：构造「队长=火焰鸡 Lv36（4 个招式）+ 第 6 只=走路草 Lv13（香甜气息）」
的 Route110 有效存档，供 battle_kill / battle_switch / battle_custom /
battle_scent 场景使用。

复制的是整条 100 字节队伍记录（已含加密区与 checkword，pid/otid 不变），
随后重算 SaveBlock1 覆盖扇区（逻辑扇区 1..4）的校验和。

用法：
  python scripts/saves/copy_party_slot.py \
      --base  bot/scenes/POKEMON_RUBY_AXVJ00/saves/bug39_oddish_name_v2.sav \
      --donor bot/scenes/POKEMON_RUBY_AXVJ00/saves/Route118_68-7.sav \
      --slot 0 --out bot/scenes/POKEMON_RUBY_AXVJ00/saves/scent_party.sav
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bot" / "tools"))
from savedit import (  # noqa: E402
    rebuild, SB1_OFF, sector_checksum, SECTOR, FOOTER, FLASH_1M,
)

MON = 100
O_PARTY, O_COUNT = 0x238, 0x234


def u16(b, o): return int.from_bytes(b[o:o + 2], "little")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--donor", required=True)
    ap.add_argument("--slot", type=int, default=0, help="目标槽位（0-based）")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    base_buf = Path(a.base).read_bytes()
    donor_buf = Path(a.donor).read_bytes()
    logical, where = rebuild(base_buf)
    dlogical, _ = rebuild(donor_buf)
    cnt = logical[SB1_OFF + O_COUNT]
    dcnt = dlogical[SB1_OFF + O_COUNT]
    if not (0 <= a.slot < cnt):
        print(f"[ERR] --slot {a.slot} 超出 base 队伍（0..{cnt-1}）")
        return 2
    if dcnt < 1:
        print("[ERR] donor 队伍为空")
        return 2

    src = dlogical[SB1_OFF + O_PARTY:SB1_OFF + O_PARTY + MON]
    dst_base = SB1_OFF + O_PARTY + a.slot * MON
    old = logical[dst_base:dst_base + MON]
    logical[dst_base:dst_base + MON] = src
    print(f"base={Path(a.base).name} partyCount={cnt} slot={a.slot} "
          f"pid {int.from_bytes(old[0:4], 'little'):08X} -> "
          f"{int.from_bytes(src[0:4], 'little'):08X}")

    out = bytearray(base_buf[:FLASH_1M])
    touched = range(SB1_OFF // SECTOR, (SB1_OFF + 0x3AC0 + SECTOR - 1) // SECTOR)
    for sid in touched:
        if sid not in where:
            continue
        phys = where[sid]
        s = phys * SECTOR
        out[s:s + SECTOR] = logical[sid * SECTOR:(sid + 1) * SECTOR]
        ck = sector_checksum(bytes(out[s:s + SECTOR]))
        out[s + FOOTER + 2] = ck & 0xFF
        out[s + FOOTER + 3] = (ck >> 8) & 0xFF
        print(f"  写回扇区{sid} (物理{phys}) checksum={ck:04X}")
    if len(base_buf) > FLASH_1M:
        out += base_buf[FLASH_1M:]

    Path(a.out).write_bytes(bytes(out))
    print(f"[OK] 写出 {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
