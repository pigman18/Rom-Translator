#!/usr/bin/env python3
"""设置 Gen3 存档的按键模式（SaveBlock2 + 0x13，optionsButtonMode）。

── 为什么需要 ────────────────────────────────────────────────────────────
PC 盒子界面只有 `optionsButtonMode == OPTIONS_BUTTON_MODE_LR` 时，
L/R 才会切换盒子（pokeruby `pokemon_storage_system_4.c` 的输入分支）。
默认存档是 NORMAL，按 R 不切盒，切盒探针会空跑。

枚举（tools/pokeruby/include/constants/global.h）：
  NORMAL     = 0
  LR         = 1
  L_EQUALS_A = 2

── 用法 ──────────────────────────────────────────────────────────────────
  # 预览
  python scripts/saves/set_button_mode.py --sav <src.sav> --mode lr
  # 真写（另存新文件，不覆盖原档）
  python scripts/saves/set_button_mode.py --sav <src.sav> --mode lr \
      --apply --out bot/scenes/POKEMON_RUBY_AXVJ00/saves/probe_boxname_switch.sav
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bot" / "tools"))
from savedit import (  # noqa: E402
    FLASH_1M,
    FOOTER,
    SB2_OFF,
    SECTOR,
    rebuild,
    sector_checksum,
)

MODES = {"normal": 0, "lr": 1, "l=a": 2, "l_equals_a": 2}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sav", required=True)
    ap.add_argument("--mode", required=True, choices=sorted(MODES))
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    sav = Path(a.sav)
    buf = sav.read_bytes()
    logical, where = rebuild(buf)
    if 0 not in where:
        print("[ERR] 逻辑扇区 0（SaveBlock2）不存在")
        return 2

    cur = logical[SB2_OFF + 0x13]
    new = MODES[a.mode]
    print(f"{sav.name}  optionsButtonMode: {cur} -> {new} ({a.mode})")
    if new > 2:
        print("[ERR] 非法模式值")
        return 2

    if not a.apply:
        print("[dry-run] 未写盘；确认后加 --apply --out <新文件>")
        return 0
    if not a.out:
        print("[ERR] --apply 需要 --out")
        return 2

    logical[SB2_OFF + 0x13] = new

    out = bytearray(buf[:FLASH_1M])
    for sid in (0,):  # SaveBlock2 只占逻辑扇区 0
        phys = where[sid]
        s = phys * SECTOR
        out[s:s + SECTOR] = logical[sid * SECTOR:(sid + 1) * SECTOR]
        ck = sector_checksum(bytes(out[s:s + SECTOR]))
        out[s + FOOTER + 2] = ck & 0xFF
        out[s + FOOTER + 3] = (ck >> 8) & 0xFF
    if len(buf) > FLASH_1M:
        out += buf[FLASH_1M:]

    Path(a.out).write_bytes(bytes(out))

    # 回读校验
    logical2, _ = rebuild(bytes(out))
    got = logical2[SB2_OFF + 0x13]
    print(f"[OK] 写出 {a.out}；回读 optionsButtonMode={got}")
    return 0 if got == new else 3


if __name__ == "__main__":
    raise SystemExit(main())
