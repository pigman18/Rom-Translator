"""由 pc_warp.sav 派生华丽大赛五字宝可梦验证存档：
把队伍第 0 只改成多刺菊石兽（species=139，日文原名/中文名 5 字），
保留其余战斗数据（HP/招式/等级）和落点，供结果页 5 字宝可梦名排版验收。

用法：
  python scripts/saves/set_contest_5char.py \
    --src bot/scenes/POKEMON_RUBY_AXVJ00/saves/pc_warp.sav \
    --dst bot/scenes/POKEMON_RUBY_AXVJ00/saves/contest_5char.sav
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bot" / "tools"))
from savedit import rebuild, SB1_OFF, SECTOR, FOOTER, sector_checksum  # noqa: E402

ORIGIN = ROOT / "roms" / "origin" / "POKEMON_RUBY_AXVJ00.gba"
JP_NAME_TABLE = 0x1CA354
JP_NAME_STRIDE = 6
O_PARTY = 0x238
SPECIES_OMASTAR = 139


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    a = ap.parse_args()

    raw_file = Path(a.src).read_bytes()
    buf = raw_file[:131072]
    logical, where = rebuild(buf)
    base = SB1_OFF + O_PARTY
    mon = bytearray(logical[base:base + 100])
    pid = u32(mon, 0)
    otid = u32(mon, 4)
    key = pid ^ otid
    sec = bytearray(mon[0x20:0x50])
    for k in range(0, 48, 4):
        sec[k:k + 4] = (u32(sec, k) ^ key).to_bytes(4, "little")

    # 定位 Growth 子结构（第一个 u16 为原有物种 282 火焰鸡）
    gslot = None
    for s in range(4):
        if u16(sec, s * 12) == 282:
            gslot = s
            break
    if gslot is None:
        raise SystemExit("未找到 Growth 子结构（species 282）")
    print(f"mon0 pid={pid:08X} Growth slot={gslot} old species={u16(sec, gslot * 12)}")
    sec[gslot * 12:gslot * 12 + 2] = SPECIES_OMASTAR.to_bytes(2, "little")

    # checksum
    cw = sum(u16(sec, k) for k in range(0, 48, 2)) & 0xFFFF
    mon[0x1C:0x1E] = cw.to_bytes(2, "little")
    for k in range(0, 48, 4):
        sec[k:k + 4] = (u32(sec, k) ^ key).to_bytes(4, "little")
    mon[0x20:0x50] = sec

    # 昵称 = 日文种名（MonName_ForDisplay 未改名→中文 5 字名）
    rom = ORIGIN.read_bytes()
    off = JP_NAME_TABLE + SPECIES_OMASTAR * JP_NAME_STRIDE
    jp = rom[off:off + JP_NAME_STRIDE]
    mon[0x08:0x12] = b"\xFF" * 10
    mon[0x08:0x08 + len(jp)] = jp
    print(f"nickname raw={mon[0x08:0x12].hex()} cw={cw:04X}")

    # 写回逻辑扇区
    logical[base:base + 100] = mon
    sid = base // SECTOR
    phys = where[sid]
    out = bytearray(buf)
    start = phys * SECTOR
    out[start:start + SECTOR] = logical[sid * SECTOR:(sid + 1) * SECTOR]
    ck = sector_checksum(bytes(out[start:start + SECTOR]))
    out[start + FOOTER + 2] = ck & 0xFF
    out[start + FOOTER + 3] = (ck >> 8) & 0xFF
    Path(a.dst).write_bytes(out)
    print(f"wrote {a.dst} ({len(out)}B) sector{sid} phys{phys} checksum={ck:04X}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
