#!/usr/bin/env python3
"""Port the Ruby JP hook tree to Sapphire JP (copy + remap ROM addresses).

用法：
    python scripts/port/rs_hook_port.py \
        --src configs/POKEMON_RUBY_AXVJ00/hook \
        --dst configs/POKEMON_SAPP_AXPJ00/hook
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rs_addr_map import BASE, RsAddrMap  # noqa: E402

TEXT_EXT = {".asm", ".s", ".c", ".h", ".bat", ".ld", ".txt", ".md"}
ADDR_RE = re.compile(r"0x(0?8[0-7][0-9A-Fa-f]{5,6})(?![0-9A-Fa-f])")


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "configs/POKEMON_RUBY_AXVJ00/hook"))
    ap.add_argument("--dst", default=str(ROOT / "configs/POKEMON_SAPP_AXPJ00/hook"))
    ap.add_argument("--copy", action="store_true", help="先复制整棵 hook 目录")
    args = ap.parse_args()
    src = Path(args.src)
    dst = Path(args.dst)

    if args.copy:
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(
            src,
            dst,
            ignore=shutil.ignore_patterns("out", "gen", "*.o", "*.elf", "*.gba"),
        )

    m = RsAddrMap()
    counts = {"mapped": 0, "kept": 0, "miss": 0}
    misses: list[str] = []
    free_sites: list[str] = []
    for p in sorted(dst.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        rel = p.relative_to(dst)
        if rel.parts and rel.parts[0] in ("out", "gen"):
            continue
        raw = p.read_bytes()
        try:
            txt = raw.decode("utf-8")
        except UnicodeDecodeError:
            txt = raw.decode("utf-8", errors="replace")
        orig_txt = txt

        def repl(mo: re.Match) -> str:
            tok = mo.group(0)
            v = int(tok, 16)
            if not (BASE <= v < BASE + 0x800000):
                counts["kept"] += 1
                return tok
            out = m.map_vma(v)
            if out is None:
                counts["miss"] += 1
                misses.append(f"{rel}: {tok}")
                return tok
            counts["mapped"] += 1
            return f"0x{out:08X}"

        txt = ADDR_RE.sub(repl, txt)
        if txt != orig_txt:
            p.write_text(txt, encoding="utf-8", newline="")

    # 检查 .org 注入点：Ruby 原址为空洞（全 00/FF）时，Sapphire 映射处也必须为空洞
    for p in sorted(dst.rglob("*.asm")):
        rel = p.relative_to(dst)
        if rel.parts and rel.parts[0] in ("out", "gen"):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for mo in re.finditer(r"^\s*\.org\s+(0x[0-9A-Fa-f]+)", text, re.M):
            addr = int(mo.group(1), 16)
            if not (BASE <= addr < BASE + 0x800000):
                continue
            off = addr - BASE
            if off + 16 > len(m.r):
                continue
            rb = m.r[off : off + 16]
            sb = m.s[off : off + 16]
            if all(b in (0x00, 0xFF) for b in rb) and not all(b in (0x00, 0xFF) for b in sb):
                free_sites.append(f"{rel}: {mo.group(0)} -> S={sb.hex()}")

    print(
        f"mapped={counts['mapped']} kept={counts['kept']} miss={counts['miss']} "
        f"free_org_mismatch={len(free_sites)}"
    )
    for x in misses[:30]:
        print("MISS", x)
    for x in free_sites[:40]:
        print("FREE_ORG_DIFF", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
