"""从中文参考 ROM（美版汉化，2 字节大端字形码）提取华丽大赛对手名，
生成 hook 用的对照表头文件，并可选同步 texts_translated.json 的对手昵称译文。

参考 ROM：work/cn_rom_ascii.gba（SHA256 84952cc9…），基底为美版 Ruby。
其 gContestOpponents 表位于 0x083C9424，entry = 64B：
  +0   species u16
  +2   nickname   （2B 大端字形码，0xFF 结尾）
  +13  trainerName
码表：work/_us_cn_ref/PMRUS_TBL.txt（key = 0x0100..0x1E5D，GBK 文本）。
中文译文再用本工程 Charmap 编码为 F7 00 hi lo。

用法：
  python scripts/text/contest_names_from_cn.py
  python scripts/text/contest_names_from_cn.py --apply-texts
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from meowth.charmap import Charmap  # noqa: E402

ORIGIN_ROM = ROOT / "roms" / "origin" / "POKEMON_RUBY_AXVJ00.gba"
CN_ROM = ROOT / "work" / "cn_rom_ascii.gba"
CN_TBL = ROOT / "work" / "_us_cn_ref" / "PMRUS_TBL.txt"
CHARMAP = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "charmap.txt"
CACHE = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "translate" / "texts_translated.json"
TEXTS = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "translate" / "texts.json"
OUT_H = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "hook" / "src" / "contest" / "ContestNames_data.h"

JP_BASE = 0x39DF50
CN_BASE = 0x3C9424
COUNT = 60
STRIDE = 64


def load_jp_charmap() -> dict[int, str]:
    rev: dict[int, str] = {}
    text = (ROOT / "tools" / "pokeruby" / "charmap.txt").read_text("utf-8", errors="ignore")
    for line in text.splitlines():
        m = re.match(r"'(.*?)'\s*=\s*([0-9A-Fa-f]{2})\b", line.strip())
        if not m:
            continue
        try:
            rev[int(m.group(2), 16)] = m.group(1).replace("\\'", "'")
        except ValueError:
            pass
    return rev


def decode_jp(raw: bytes, rev: dict[int, str]) -> str:
    out = []
    for b in raw:
        if b == 0xFF:
            break
        out.append(rev.get(b, f"<{b:02X}>"))
    return "".join(out)


def load_cn_table() -> dict[int, str]:
    tbl: dict[int, str] = {}
    text = CN_TBL.read_bytes().decode("gbk", errors="replace")
    for line in text.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        try:
            tbl[int(k, 16)] = v
        except ValueError:
            pass
    return tbl


def decode_cn(raw: bytes, tbl: dict[int, str]) -> str | None:
    out: list[str] = []
    j = 0
    while j + 1 < len(raw):
        if raw[j] == 0xFF:
            break
        code = (raw[j] << 8) | raw[j + 1]
        j += 2
        if code == 0xFFFF:
            break
        ch = tbl.get(code)
        if ch is None:
            return None
        out.append(ch)
    return "".join(out) if out else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply-texts", action="store_true",
                    help="把对手昵称译文同步为中文参考 ROM 名（写入 texts_translated.json）")
    args = ap.parse_args()

    origin = ORIGIN_ROM.read_bytes()
    cn = CN_ROM.read_bytes()
    jp_rev = load_jp_charmap()
    cn_tbl = load_cn_table()
    cm = Charmap(CHARMAP)
    cache = json.loads(CACHE.read_text("utf-8"))
    cache_by_orig: dict[str, str] = {}
    for e in cache:
        o = e.get("original")
        if o is not None and o not in cache_by_orig:
            cache_by_orig[o] = e.get("translated") or ""

    rows: list[tuple[bytes, str, str, str, str]] = []
    for i in range(COUNT):
        oe = origin[JP_BASE + i * STRIDE:JP_BASE + (i + 1) * STRIDE]
        ce = cn[CN_BASE + i * STRIDE:CN_BASE + (i + 1) * STRIDE]
        jp_nick = decode_jp(oe[2:13], jp_rev)
        jp_trainer = decode_jp(oe[13:21], jp_rev)
        cn_nick = decode_cn(ce[2:13], cn_tbl)
        cn_trainer = decode_cn(ce[13:21], cn_tbl)
        if cn_nick is None:
            cn_nick = cache_by_orig.get(jp_nick, "")
        if cn_trainer is None:
            cn_trainer = cache_by_orig.get(jp_trainer, "")
        if not cn_trainer:
            raise SystemExit(f"entry {i}: no CN trainer name for {jp_trainer}")
        if not cn_nick:
            raise SystemExit(f"entry {i}: no CN nickname for {jp_nick}")
        if len(cn_nick) > 3 or len(cn_trainer) > 2:
            raise SystemExit(f"entry {i}: name too long for 12px slot: {cn_nick}/{cn_trainer}")
        rows.append((oe[13:21], jp_nick, jp_trainer, cn_nick, cn_trainer))

    lines: list[str] = [
        "/* 自动生成：scripts/text/contest_names_from_cn.py —— 请勿手改 */",
        "#ifndef CONTEST_NAMES_DATA_H",
        "#define CONTEST_NAMES_DATA_H",
        "#include <stdint.h>",
        "",
        "static const uint8_t kContestTrainerJp[60][8] = {",
    ]
    for jp_raw, _, _, _, _ in rows:
        vals = ", ".join(f"0x{x:02X}" for x in jp_raw)
        lines.append(f"    {{ {vals} }},")
    lines.append("};")
    lines.append("")
    lines.append("static const uint8_t kContestTrainerCn[60][16] = {")
    for _, _, _, _, cn_tr in rows:
        enc = bytes(cm.encode(cn_tr)) + b"\xFF"
        if len(enc) > 16:
            raise SystemExit(f"CN trainer name too long: {cn_tr} ({len(enc)}B)")
        padded = enc + b"\x00" * (16 - len(enc))
        vals = ", ".join(f"0x{x:02X}" for x in padded)
        lines.append(f"    {{ {vals} }},")
    lines += ["};", "", "#endif /* CONTEST_NAMES_DATA_H */"]
    OUT_H.write_text("\n".join(lines) + "\n", encoding="utf-8")

    for i, (_, jp_nick, jp_tr, cn_nick, cn_tr) in enumerate(rows):
        print(f"{i:02d} {jp_nick} -> {cn_nick} | {jp_tr} -> {cn_tr}")
    print(f"wrote {OUT_H}")

    if args.apply_texts:
        nick_map = {jp_nick: cn_nick for _, jp_nick, _, cn_nick, _ in rows}
        changed = 0
        for e in cache:
            o = e.get("original")
            if o in nick_map and e.get("translated") != nick_map[o]:
                e["translated"] = nick_map[o]
                changed += 1
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
        print(f"updated {changed} nickname cache entries")

        texts = json.loads(TEXTS.read_text("utf-8"))
        tchanged = 0
        for e in texts.get("entries", []):
            if e.get("module") != "对战塔训练家":
                continue
            o = e.get("original")
            if o in nick_map and e.get("translated") != nick_map[o]:
                e["translated"] = nick_map[o]
                tchanged += 1
        TEXTS.write_text(json.dumps(texts, ensure_ascii=False, separators=(",", ":")),
                         encoding="utf-8")
        print(f"updated {tchanged} texts.json entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
