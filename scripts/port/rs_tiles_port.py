#!/usr/bin/env python3
"""Port Ruby JP tiles metadata + edited PNGs to Sapphire JP (skip title logo/banner).

用法：
    python scripts/port/rs_tiles_port.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rs_addr_map import BASE, RsAddrMap  # noqa: E402

SRC = ROOT / "configs/POKEMON_RUBY_AXVJ00/tiles"
DST = ROOT / "configs/POKEMON_SAPP_AXPJ00/tiles"
SKIP_PREFIXES = {"0x0836D268", "0x0836EC6C"}  # title logo / banner 保留日版
ADDR_FIELDS = {"rom_address", "address", "current_value", "tilemap_address"}


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    m = RsAddrMap()
    if DST.exists():
        shutil.rmtree(DST)
    (DST / "meta").mkdir(parents=True)

    def map_val(v: str) -> str:
        try:
            a = int(v, 16)
        except Exception:
            return v
        if BASE <= a < BASE + 0x800000:
            out = m.map_vma(a)
            if out is not None:
                return f"0x{out:08X}"
        return v

    def walk(o, old_pref: str, new_pref: str):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if k in ADDR_FIELDS and isinstance(v, str):
                    o[k] = map_val(v)
                elif k == "palette_banks" and isinstance(v, dict):
                    o[k] = {bk: map_val(pv) if isinstance(pv, str) else pv for bk, pv in v.items()}
                else:
                    o[k] = walk(v, old_pref, new_pref)
        elif isinstance(o, list):
            for i, x in enumerate(o):
                o[i] = walk(x, old_pref, new_pref)
            return o
        elif isinstance(o, str):
            return o.replace(old_pref, new_pref)
        return o

    kept = 0
    for mp in sorted((SRC / "meta").glob("*_meta.json")):
        meta = json.loads(mp.read_text(encoding="utf-8"))
        old_pref = mp.name[: -len("_meta.json")]
        if old_pref in SKIP_PREFIXES or meta.get("name") in SKIP_PREFIXES:
            continue
        old_addr = meta.get("rom_address", old_pref)
        new_addr = map_val(old_addr)
        new_pref = new_addr if new_addr != old_addr else old_pref
        walk(meta, old_pref, new_pref)
        # 写 meta（新文件名）
        out_meta = DST / "meta" / f"{new_pref}_meta.json"
        out_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        # 复制并改名前缀匹配的 PNG
        for p in SRC.glob(f"{old_pref}*.png"):
            shutil.copy2(p, DST / p.name.replace(old_pref, new_pref, 1))
        # meta 目录下的 palette png
        for p in (SRC / "meta").glob(f"{old_pref}*.png"):
            shutil.copy2(p, DST / "meta" / p.name.replace(old_pref, new_pref, 1))
        kept += 1
        print(f"{old_pref} -> {new_pref}  sprites={len(meta.get('sprites') or [])}")
    print(f"ported {kept} tile metas -> {DST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
