#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档105: 从原版 `0x083A4A44` 取 355 项×8B，展开为每项前 8B 原样 + 24B 零填充的 stride-32 镜像表（11360B），供共享 `move×32` 索引读取。

"""生成 gContestMoves 的 stride-32 镜像表（供摘要华丽大赛页共享索引访问）。

背景（2026-12-18 实测）：
- 流水线把 `gMoveNames`（0x081CACFC，355×8B）扩成 stride 32（0x08E70AF4）。
- 摘要华丽大赛技能页有 3 处代码把同一个 `move*8` 寄存器同时用于
  `gMoveNames` 和 `gContestMoves`（0x083A4A44，355×8B）：
    * 0x0809CA1C -> 0x0809CAB8（gContestMoves 读 category）
    * 0x0809CB28/40 -> 0x0809CBC0（gContestMoves 读 category）
    * 0x080A7818 -> 0x080A7832（gContestMoves 读 effect）
  步长改为 ×32 后 gContestMoves 访问按 32 步长读取，越界读到随机字节
  → 类别图标错乱（部分显示成别的类别/花图块），按 A 切换时崩溃。
- 本脚本把原版 gContestMoves 355 项按 stride 32 展开成镜像表（每项前
  8 字节原样 + 24 字节 0），由 hook/patches/contest_moves_stride32.asm
  放在 0x08900000 并把上述 3 处基址字面量指向它；其余 stride 8 引用的
  代码仍读原表 0x083A4A44。

输出：configs/POKEMON_RUBY_AXVJ00/hook/assets/contest_moves_stride32.bin
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = ROOT / "roms/origin/POKEMON_RUBY_AXVJ00.gba"
OUT = ROOT / "configs/POKEMON_RUBY_AXVJ00/hook/assets/contest_moves_stride32.bin"

BASE = 0x083A4A44
COUNT = 355
OLD_STRIDE = 8
NEW_STRIDE = 32


def main() -> int:
    rom = ORIGIN.read_bytes()
    off = BASE - 0x08000000
    raw = rom[off:off + COUNT * OLD_STRIDE]
    if len(raw) != COUNT * OLD_STRIDE:
        raise SystemExit(f"gContestMoves 读取越界: off=0x{off:X}")
    blob = bytearray()
    for i in range(COUNT):
        entry = raw[i * OLD_STRIDE:(i + 1) * OLD_STRIDE]
        blob += entry + b"\x00" * (NEW_STRIDE - OLD_STRIDE)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(blob)
    print(f"wrote {OUT} ({len(blob)}B, {COUNT} entries x {NEW_STRIDE}B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
