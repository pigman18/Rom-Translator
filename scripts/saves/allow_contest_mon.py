"""由 all 存档派生可参加华丽大赛的队伍存档。

背景：all 存档位于 Lilycove Contest Lobby（Master 级，gSpecialVar_ContestRank=3），
队伍 6 只的 5 项华丽大赛缎带均为 0；`CanMonParticipateInContest` 对
ribbon < rank 返回 0，选宠界面 6 只全部显示 `でられません`。
本脚本把指定槽位（默认 0）的 5 项华丽大赛缎带设为 3（已取得 Hyper 级，
可报 Master 级），保留冠军缎带等其他位，重新加密并重算扇区校验和。

用法：
  python scripts/saves/allow_contest_mon.py \
    --src roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav \
    --dst bot/scenes/POKEMON_RUBY_AXVJ00/saves/contest_all_allowed.sav \
    --slot 0
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bot" / "tools"))
from savedit import rebuild, SB1_OFF, SECTOR, FOOTER, sector_checksum  # noqa: E402

ORDER = [
    [0, 1, 2, 3], [0, 1, 3, 2], [0, 2, 1, 3], [0, 3, 1, 2],
    [0, 2, 3, 1], [0, 3, 2, 1], [1, 0, 2, 3], [1, 0, 3, 2],
    [2, 0, 1, 3], [3, 0, 1, 2], [2, 0, 3, 1], [3, 0, 2, 1],
    [1, 2, 0, 3], [1, 3, 0, 2], [2, 1, 0, 3], [3, 1, 0, 2],
    [2, 3, 0, 1], [3, 2, 0, 1], [1, 2, 3, 0], [1, 3, 2, 0],
    [2, 1, 3, 0], [3, 1, 2, 0], [2, 3, 1, 0], [3, 2, 1, 0],
]
O_PARTY_COUNT = 0x234
O_PARTY = 0x238
RIBBON_MASK_CONTEST = 0x7FFF       # cool/beauty/cute/smart/tough: 5 × 3 bit
RIBBON_ALL_3 = 0x36DB              # 5 × (3 << 0/3/6/9/12)
RIBBON_CHAMPION = 0x8000           # bit 15，保留原位


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--slot", type=int, default=0)
    a = ap.parse_args()
    if not 0 <= a.slot < 6:
        raise SystemExit("slot 必须在 0..5")

    raw = Path(a.src).read_bytes()
    buf = raw[:131072]
    logical, where = rebuild(buf)
    count = logical[SB1_OFF + O_PARTY_COUNT]
    if a.slot >= count:
        raise SystemExit(f"slot {a.slot} 超出队伍数量 {count}")

    base = SB1_OFF + O_PARTY + a.slot * 100
    mon = bytearray(logical[base:base + 100])
    pid = u32(mon, 0)
    otid = u32(mon, 4)
    key = pid ^ otid
    sec = bytearray(mon[0x20:0x50])
    for k in range(0, 48, 4):
        sec[k:k + 4] = (u32(sec, k) ^ key).to_bytes(4, "little")

    misc_slot = ORDER[pid % 24][3]
    off = misc_slot * 12 + 8
    ribbons = u32(sec, off)
    new_ribbons = (ribbons & ~RIBBON_MASK_CONTEST & 0xFFFFFFFF) | RIBBON_ALL_3
    print(f"slot={a.slot} pid={pid:08X} misc_slot={misc_slot} "
          f"ribbons={ribbons:08X} -> {new_ribbons:08X}")
    sec[off:off + 4] = new_ribbons.to_bytes(4, "little")

    # 重算 BoxPokemon checksum（解密后 48B 按 u16 求和）
    cw = sum(u16(sec, k) for k in range(0, 48, 2)) & 0xFFFF
    mon[0x1C:0x1E] = cw.to_bytes(2, "little")
    # 重新加密
    for k in range(0, 48, 4):
        sec[k:k + 4] = (u32(sec, k) ^ key).to_bytes(4, "little")
    mon[0x20:0x50] = sec
    logical[base:base + 100] = mon

    sid = base // SECTOR
    phys = where[sid]
    out = bytearray(buf)
    start = phys * SECTOR
    out[start:start + SECTOR] = logical[sid * SECTOR:(sid + 1) * SECTOR]
    ck = sector_checksum(bytes(out[start:start + SECTOR]))
    out[start + FOOTER + 2] = ck & 0xFF
    out[start + FOOTER + 3] = (ck >> 8) & 0xFF
    if len(raw) > 131088:
        out += raw[131072:]
    Path(a.dst).write_bytes(out)
    print(f"wrote {a.dst} ({len(out)}B) sector{sid} phys{phys} checksum={ck:04X}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
