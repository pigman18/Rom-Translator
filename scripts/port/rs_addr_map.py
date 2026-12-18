#!/usr/bin/env python3
"""Ruby JP (AXVJ) -> Sapphire JP (AXPJ) ROM address mapper.

Ruby and Sapphire JP are built from the same Gen3 codebase: most regions
shift by a small constant, so a 16-byte unique-anchor map gives the local
delta for any Ruby file offset.

用法：
    python scripts/port/rs_addr_map.py 0x080032F8 0x081CA354 0x39A648
"""
from __future__ import annotations

import argparse
import bisect
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = 0x08000000
RUBY_ROM = ROOT / "roms" / "origin" / "POKEMON_RUBY_AXVJ00.gba"
SAPPHIRE_ROM = ROOT / "roms" / "origin" / "POKEMON_SAPP_AXPJ00.gba"


class RsAddrMap:
    def __init__(self, ruby_rom: Path = RUBY_ROM, sapphire_rom: Path = SAPPHIRE_ROM):
        self.r = Path(ruby_rom).read_bytes()
        self.s = Path(sapphire_rom).read_bytes()
        self._build()

    def _build(self) -> None:
        idx: dict[bytes, list[int]] = {}
        s = self.s
        n = len(s) - 16
        for i in range(n):
            idx.setdefault(s[i : i + 16], []).append(i)
        anchors: list[tuple[int, int]] = []
        r = self.r
        for i in range(0, len(r) - 16, 4):
            hits = idx.get(r[i : i + 16])
            if hits and len(hits) == 1:
                anchors.append((i, hits[0] - i))
        self.anchors = anchors
        self.keys = [a[0] for a in anchors]

    def local_delta(self, ruby_off: int, *, window: int = 0x10000) -> int | None:
        i = bisect.bisect_left(self.keys, ruby_off)
        cand = self.anchors[max(0, i - 24) : i + 24]
        cand = [a for a in cand if abs(a[0] - ruby_off) < window]
        if not cand:
            return None
        counts = Counter(d for _, d in cand)
        return counts.most_common(1)[0][0]

    def map_off(self, ruby_off: int) -> int | None:
        if not (0 <= ruby_off < len(self.r)):
            return None
        d = self.local_delta(ruby_off)
        if d is None:
            return None
        out = ruby_off + d
        if not (0 <= out < len(self.s)):
            return None
        return out

    def map_addr(self, addr: int) -> int | None:
        """Map a ROM VMA (0x08xxxxxx) or file offset to a Sapphire VMA/file offset."""
        is_vma = addr >= BASE
        off = addr - BASE if is_vma else addr
        out = self.map_off(off)
        if out is None:
            return None
        return BASE + out if is_vma else out

    def map_vma(self, vma: int) -> int | None:
        out = self.map_off(vma - BASE)
        return None if out is None else BASE + out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("addrs", nargs="+")
    args = ap.parse_args()
    m = RsAddrMap()
    for tok in args.addrs:
        a = int(tok, 16)
        out = m.map_addr(a)
        d = None if out is None else out - a
        print(f"0x{a:08X} -> 0x{out:08X} (delta {d:+d})" if out is not None else f"0x{a:08X} -> ?", end="")
        if out is not None:
            is_vma = a >= BASE
            ro = a - BASE if is_vma else a
            so = out - BASE if is_vma else out
            print(f"  R={m.r[ro:ro+8].hex()} S={m.s[so:so+8].hex()}")
        else:
            print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
