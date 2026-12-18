#!/usr/bin/env python3
"""从 RSC 汉化组《宝可梦 蓝宝石》美版基底 ROM 提取固定表译文并映射到日版条目。

美版蓝宝石（RSC 汉化组）使用 2 字节大端字形码（PMRUS_TBL，与项目 charmap 同码）
+ 单字节 PCS 控制/标点。所有地址均为经本 ROM 实测定位得到的文件偏移
（指针值需减 0x08000000）。

只替换“高置信度”条目：
- 同一日文原文在美版所有对应索引上的译文一致（无冲突）；
- 同一原文在多个模块间译文一致（缓存/lexicon 以原文为全局键）；
- 解码结果有效（无未知控制码/乱码）、含中文；
- 说明类文本按日版模块配置折行后不截断。

应用时会同步修改 lexicon 中同名固定表条目（构建阶段 lexicon 优先于缓存）。

用法：
    python scripts/us_cn/rsc_sapphire_tables.py
    python scripts/us_cn/rsc_sapphire_tables.py --json-out work/_rsc_report.json
    python scripts/us_cn/rsc_sapphire_tables.py --apply
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
try:
    from rt.text_wrap import wrap_text
except Exception:  # pragma: no cover
    wrap_text = None

DEFAULT_US_ROM = ROOT / "roms/translated/宝可梦 蓝宝石 中文名 日版风格[RSC汉化组].gba"
DEFAULT_TEXTS = ROOT / "configs/POKEMON_SAPP_AXPJ00/translate/texts.json"
DEFAULT_CACHE = ROOT / "configs/POKEMON_SAPP_AXPJ00/translate/texts_translated.json"
CHARMAP = ROOT / "configs/POKEMON_SAPP_AXPJ00/charmap.txt"
SYM = ROOT / "tools/Pokemon_GBA_Font_Patch/symbols/pokesapphire/pokesapphire.sym"

# 实测 RSC US Sapphire 表地址（文件偏移）
US_SPECIES_BASE, US_SPECIES_STRIDE, US_SPECIES_COUNT = 0x1F7114, 11, 412
US_MOVES_BASE, US_MOVES_STRIDE, US_MOVES_COUNT = 0x1F82C8, 13, 355
US_CLASSES_BASE, US_CLASSES_STRIDE, US_CLASSES_COUNT = 0x1F01B0, 13, 58
US_ABILITIES_BASE, US_ABILITIES_STRIDE, US_ABILITIES_COUNT = 0x1FA1F0, 13, 78
US_TYPES_BASE, US_TYPES_STRIDE, US_TYPES_COUNT = 0x1F9818, 7, 18
US_NATURES_PTR, US_NATURES_COUNT = 0x3C107C, 25
US_CONTEST_CAT_PTR, US_CONTEST_CAT_COUNT = 0x3CAFE8, 5
US_DEX_BASE, US_DEX_STRIDE, US_DEX_COUNT = 0x3B18D0, 36, 387
US_DEX_DESC_P1, US_DEX_DESC_P2 = 0x10, 0x14
US_MOVE_DESC_PTR, US_MOVE_DESC_COUNT = 0x3C0A50, 354
US_ABILITY_DESC_PTR, US_ABILITY_DESC_COUNT = 0x1FA0B8, 78
US_ITEMS_BASE, US_ITEMS_STRIDE = 0x3C55DC, 44
US_ITEM_NAME_OFF, US_ITEM_DESC_PTR_OFF = 0, 0x14
US_DECOR_BASE, US_DECOR_STRIDE, US_DECOR_NAME_OFF = 0x3EB73C, 32, 1
US_TRAINERS_BASE, US_TRAINERS_STRIDE, US_TRAINERS_NAME_OFF = 0x1F04A4, 40, 4

JP_DEX_BASE = 0x08384730
JP_DEX_DESC_PTR_OFF = 0x0C
JP_DEX_STRIDE = 28
JP_ITEMS_BASE = 0x0839A62C
JP_ITEM_STRIDE = 40
JP_ITEM_DESC_PTR_OFF = 0x10
JP_MAP_PTR_BASE = 0x083BEF54
JP_MAP_PTR_STRIDE = 8

US_MAP_SYM_DELTA = 0x20

# 美版译文存在明显错误时保留现有日版译文
EXCLUDE = {
    "特性名": {"ノーてんき": "美版把特性 ノーてんき 误译成性格名「乐天」，保留现译「无关天气」"},
}


def load_charmap():
    single = {}
    double = {}
    for raw in CHARMAP.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        try:
            key = int(k, 16)
        except ValueError:
            continue
        if len(k) <= 2:
            single[key] = v
        elif len(k) == 4:
            double[key] = v
    return single, double


class Decoded:
    __slots__ = ("text", "notes", "length", "has_eos")

    def __init__(self, text, notes, length, has_eos):
        self.text = text
        self.notes = notes
        self.length = length
        self.has_eos = has_eos


def decode_at(rom, off, limit, single, double):
    out = []
    notes = []
    i = off
    end = min(len(rom), off + limit)
    while i < end:
        b = rom[i]
        if b == 0xFF:
            return Decoded("".join(out), notes, i - off + 1, True)
        if b == 0xFE:
            out.append("\n")
            i += 1
            continue
        if b == 0xFB:
            out.append("\\p")
            i += 1
            continue
        if b == 0xFA:
            out.append("\\l")
            i += 1
            continue
        if b == 0xFC:
            if i + 1 < end:
                arg = rom[i + 1]
                if arg == 0:
                    out.append("{NAME_END}")
                else:
                    notes.append(f"FC{arg:02X}")
                    out.append("{FC%02X}" % arg)
                i += 2
                continue
            notes.append("FC_TRUNC")
            i += 1
            continue
        if b == 0xFD:
            if i + 1 < end:
                arg = rom[i + 1]
                notes.append(f"FD{arg:02X}")
                out.append("{FD%02X}" % arg)
                i += 2
                continue
            notes.append("FD_TRUNC")
            i += 1
            continue
        if 0x01 <= b <= 0x1E and i + 1 < end:
            key = (b << 8) | rom[i + 1]
            if key in double:
                out.append(double[key])
                i += 2
                continue
        ch = single.get(b)
        if ch is not None:
            out.append(ch)
            i += 1
            continue
        notes.append(f"?{b:02X}")
        out.append(f"<{b:02X}>")
        i += 1
    return Decoded("".join(out), notes, end - off, False)


def decode_ptr(rom, ptr, single, double, limit=600):
    off = ptr - 0x08000000
    if not (0 <= off < len(rom)):
        return Decoded("", [f"BADPTR:{ptr:08X}"], 0, False)
    return decode_at(rom, off, limit, single, double)


def read_u32(rom, off):
    if not (0 <= off <= len(rom) - 4):
        return 0
    return struct.unpack_from("<I", rom, off)[0]


def flatten(s):
    s = s.replace("{NAME_END}", "")
    s = s.replace("\\p", "").replace("\\l", "")
    s = s.replace("\n", "")
    return s.strip()


def has_cjk(s):
    return any("一" <= c <= "鿿" for c in s)


def is_clean(s):
    if not s:
        return False
    if any(x in s for x in ("<", ">", "{FD", "{FC", "{NAME_END}")):
        return False
    stripped = re.sub(r"\\[0-9A-Fa-f]{2}", "", s)
    return "\\" not in stripped


def extract_fixed(rom, base, stride, count, name_off, single, double, limit=None):
    rows = []
    lim = limit if limit is not None else stride - name_off
    for idx in range(count):
        off = base + idx * stride + name_off
        rows.append(decode_at(rom, off, lim, single, double))
    return rows


def load_texts(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    by_mod = {}
    for e in data["entries"]:
        by_mod.setdefault(e["module"], []).append(e)
    return data, by_mod


def us_map_names(rom, single, double):
    rows = []
    for line in SYM.read_text(encoding="utf-8", errors="ignore").splitlines():
        if " sMapName_" not in line:
            continue
        parts = line.split()
        if len(parts) < 4:
            continue
        addr = int(parts[0], 16) + US_MAP_SYM_DELTA
        d = decode_ptr(rom, addr, single, double, limit=120)
        rows.append((parts[-1], addr, d))
    return rows


def build_extraction(rom, texts_by_mod, single, double):
    result = {}
    issues = []

    def add(mod, entry, text, info):
        result.setdefault(mod, []).append((entry, text, info))

    rows = extract_fixed(rom, US_SPECIES_BASE, US_SPECIES_STRIDE, US_SPECIES_COUNT, 0, single, double)
    for e in texts_by_mod.get("宝可梦名", []):
        ti = e["table_index"]
        d = rows[ti]
        add("宝可梦名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    rows = extract_fixed(rom, US_MOVES_BASE, US_MOVES_STRIDE, US_MOVES_COUNT, 0, single, double)
    for e in texts_by_mod.get("招式名", []):
        ti = e["table_index"]
        d = rows[ti + 1]
        add("招式名", e, flatten(d.text), {"idx": ti + 1, "eos": d.has_eos, "notes": d.notes})

    rows = extract_fixed(rom, US_CLASSES_BASE, US_CLASSES_STRIDE, US_CLASSES_COUNT, 0, single, double)
    for e in texts_by_mod.get("训练家名", []):
        ti = e["table_index"]
        d = rows[ti]
        add("训练家名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    rows = extract_fixed(rom, US_ABILITIES_BASE, US_ABILITIES_STRIDE, US_ABILITIES_COUNT, 0, single, double)
    for e in texts_by_mod.get("特性名", []):
        ti = e["table_index"]
        d = rows[ti + 1]
        add("特性名", e, flatten(d.text), {"idx": ti + 1, "eos": d.has_eos, "notes": d.notes})

    rows = extract_fixed(rom, US_TYPES_BASE, US_TYPES_STRIDE, US_TYPES_COUNT, 0, single, double)
    for e in texts_by_mod.get("属性名", []):
        ti = e["table_index"]
        d = rows[ti]
        add("属性名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("性格名", []):
        ti = e["table_index"]
        ptr = read_u32(rom, US_NATURES_PTR + ti * 4)
        d = decode_ptr(rom, ptr, single, double, 80)
        add("性格名", e, flatten(d.text), {"idx": ti, "ptr": f"{ptr:08X}", "notes": d.notes})

    contest_map = {"うつくしい": 1, "かわいい": 2, "かしこい": 3, "たくましい": 4}
    for e in texts_by_mod.get("属性名-华丽大赛", []):
        orig = e["original"]
        idx = contest_map.get(orig)
        if idx is None:
            issues.append(f"属性名-华丽大赛 未知原文 {orig!r}")
            continue
        ptr = read_u32(rom, US_CONTEST_CAT_PTR + idx * 4)
        d = decode_ptr(rom, ptr, single, double, 60)
        add("属性名-华丽大赛", e, flatten(d.text), {"idx": idx, "ptr": f"{ptr:08X}", "notes": d.notes})

    dex_rows = extract_fixed(rom, US_DEX_BASE, US_DEX_STRIDE, US_DEX_COUNT, 0, single, double, limit=12)
    for e in texts_by_mod.get("图鉴分类名", []):
        ti = e["table_index"]
        d = dex_rows[ti]
        add("图鉴分类名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("图鉴说明", []):
        ps = e.get("pointer_sources") or []
        if not ps:
            issues.append(f"图鉴说明 无 pointer_sources original={e['original'][:20]!r}")
            continue
        site = int(ps[0], 16)
        num = site - JP_DEX_BASE - JP_DEX_DESC_PTR_OFF
        if num < 0 or num % JP_DEX_STRIDE != 0:
            issues.append(f"图鉴说明 指针槽不整除 {ps[0]}")
            continue
        species = num // JP_DEX_STRIDE
        if not (0 <= species < US_DEX_COUNT):
            issues.append(f"图鉴说明 species 越界 {species}")
            continue
        p1 = read_u32(rom, US_DEX_BASE + species * US_DEX_STRIDE + US_DEX_DESC_P1)
        p2 = read_u32(rom, US_DEX_BASE + species * US_DEX_STRIDE + US_DEX_DESC_P2)
        d1 = decode_ptr(rom, p1, single, double, 300)
        d2 = decode_ptr(rom, p2, single, double, 300)
        full = flatten(d1.text) + flatten(d2.text)
        add("图鉴说明", e, full, {"species": species, "p1": f"{p1:08X}", "p2": f"{p2:08X}", "notes": d1.notes + d2.notes})

    for e in texts_by_mod.get("招式说明", []):
        ti = e["table_index"]
        ptr = read_u32(rom, US_MOVE_DESC_PTR + ti * 4)
        d = decode_ptr(rom, ptr, single, double, 300)
        add("招式说明", e, flatten(d.text), {"idx": ti, "ptr": f"{ptr:08X}", "notes": d.notes})

    for e in texts_by_mod.get("特性说明", []):
        ti = e["table_index"]
        ptr = read_u32(rom, US_ABILITY_DESC_PTR + ti * 4)
        d = decode_ptr(rom, ptr, single, double, 300)
        add("特性说明", e, flatten(d.text), {"idx": ti, "ptr": f"{ptr:08X}", "notes": d.notes})

    for e in texts_by_mod.get("道具名", []):
        ti = e["table_index"]
        d = decode_at(rom, US_ITEMS_BASE + ti * US_ITEMS_STRIDE + US_ITEM_NAME_OFF, 16, single, double)
        add("道具名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("道具说明", []):
        ps = e.get("pointer_sources") or []
        idxs = []
        for p in ps:
            num = int(p, 16) - JP_ITEMS_BASE - JP_ITEM_DESC_PTR_OFF
            if num >= 0 and num % JP_ITEM_STRIDE == 0:
                idxs.append(num // JP_ITEM_STRIDE)
        if not idxs:
            issues.append(f"道具说明 无有效槽 {e['original'][:20]!r}")
            continue
        texts = []
        for idx in idxs:
            ptr = read_u32(rom, US_ITEMS_BASE + idx * US_ITEMS_STRIDE + US_ITEM_DESC_PTR_OFF)
            d = decode_ptr(rom, ptr, single, double, 300)
            texts.append((idx, flatten(d.text), d.notes, ptr))
        uniq = sorted({t[1] for t in texts})
        if len(uniq) != 1:
            issues.append(f"道具说明 多槽译文不一致 idxs={idxs[:6]} texts={uniq[:3]}")
        idx, txt, notes, ptr = texts[0]
        add("道具说明", e, txt, {"items": idxs, "ptr": f"{ptr:08X}", "notes": notes})

    for e in texts_by_mod.get("秘密基地装饰名", []):
        ti = e["table_index"]
        d = decode_at(rom, US_DECOR_BASE + ti * US_DECOR_STRIDE + US_DECOR_NAME_OFF, 16, single, double)
        add("秘密基地装饰名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("训练家个人名", []):
        ti = e["table_index"]
        d = decode_at(rom, US_TRAINERS_BASE + ti * US_TRAINERS_STRIDE + US_TRAINERS_NAME_OFF, 12, single, double)
        add("训练家个人名", e, flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    us_maps = us_map_names(rom, single, double)
    us_map_seq = [flatten(d.text) for _, _, d in us_maps]
    jp_map_slots = {}
    for e in texts_by_mod.get("地点名", []):
        for p in e.get("pointer_sources") or []:
            num = int(p, 16) - JP_MAP_PTR_BASE
            if num < 0 or num % JP_MAP_PTR_STRIDE != 0:
                issues.append(f"地点名 指针槽不整除 {p}")
                continue
            jp_map_slots[num // JP_MAP_PTR_STRIDE] = e["original"]
    if 0 not in jp_map_slots:
        jp_map_slots[0] = "__LITTLEROOT__"
    seq_slots = sorted(jp_map_slots)
    next_us = 0
    orig_to_us = {}
    orig_first_slot = {}
    for s in seq_slots:
        orig = jp_map_slots[s]
        if orig == "とくしゅ":
            continue
        if orig in orig_first_slot:
            continue
        orig_first_slot[orig] = s
        if next_us < len(us_map_seq):
            if next_us == len(us_map_seq) - 1 and us_map_seq[next_us] == "":
                issues.append("地点名 US 符号顺序不足")
                break
            orig_to_us[orig] = us_map_seq[next_us]
            next_us += 1
        else:
            issues.append(f"地点名 US 符号耗尽 slot={s} orig={orig!r}")
    for e in texts_by_mod.get("地点名", []):
        orig = e["original"]
        if orig == "とくしゅ":
            add("地点名", e, "特殊", {"slot": 87, "skip": "US无对应符号，保留现译"})
            continue
        txt = orig_to_us.get(orig)
        if txt is None:
            continue
        if "{FD08}" in txt:
            txt = txt.replace("{FD08}", "\\08团")
        add("地点名", e, txt, {"slot": orig_first_slot.get(orig), "orig": orig})

    return result, issues


def effective_text(mod, text):
    t = flatten(text)
    if mod == "特性说明":
        t = t.rstrip("。")
    return t


def flat_wrapped(s):
    return s.replace("\\n", "").replace("\n", "")


def fits_box(mod, text, cfg):
    if wrap_text is None:
        return True
    wc = cfg.get("word_count")
    ml = cfg.get("max_lines")
    wp = cfg.get("wrap_pages", True)
    if wc and ml and wp is False:
        out = wrap_text(text, word_count=wc, wrap_pages=False, max_lines=ml)
        return flat_wrapped(out) == text
    return True


def load_lexicon(lex_dir):
    files = {}
    for fp in sorted(lex_dir.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            files[fp] = data
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(DEFAULT_US_ROM))
    ap.add_argument("--texts", default=str(DEFAULT_TEXTS))
    ap.add_argument("--cache", default=str(DEFAULT_CACHE))
    ap.add_argument("--lexicon-dir", default="")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json-out", default="")
    ap.add_argument("--module", default="", help="仅报告指定模块")
    args = ap.parse_args()

    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    rom = Path(args.rom).read_bytes()
    single, double = load_charmap()
    texts, by_mod = load_texts(Path(args.texts))
    result, issues = build_extraction(rom, by_mod, single, double)
    modules_cfg = texts.get("modules", {})
    cache_path = Path(args.cache)
    lex_dir = Path(args.lexicon_dir) if args.lexicon_dir else (cache_path.parent / "lexicon")
    cache_data = json.loads(cache_path.read_text(encoding="utf-8"))
    cache_by_orig = {x["original"]: x for x in cache_data}
    lexicon_files = load_lexicon(lex_dir)

    print(f"ROM: {Path(args.rom).name} ({len(rom)} B)")
    print(f"extract issues: {len(issues)}")
    for it in issues[:20]:
        print("  ISSUE:", it)

    # texts_translated.json / lexicon 都以原文为全局键：同一原文在多个模块
    # 需要不同译文时无法同时满足，整条跳过不改。
    raw_by_orig = {}
    for mod, rows in result.items():
        for e, us, info in rows:
            raw_by_orig.setdefault(e["original"], []).append(effective_text(mod, us))
    cross_conflict = {
        o: sorted(set(ts)) for o, ts in raw_by_orig.items() if len(set(ts)) > 1
    }

    report = {}
    applied_by_orig = {}
    total = {"changed": 0, "same": 0, "missing": 0, "skip_conflict": 0,
             "skip_invalid": 0, "skip_overflow": 0}

    for mod, rows in result.items():
        if args.module and args.module != mod:
            continue
        groups = {}
        order = []
        for e, us, info in rows:
            o = e["original"]
            if o not in groups:
                groups[o] = []
                order.append(o)
            groups[o].append((e, effective_text(mod, us), info))
        cfg = modules_cfg.get(mod, {})
        stats = {"entries": len(rows), "unique": len(order), "changed": 0, "same": 0, "missing": 0,
                 "skip_conflict": 0, "skip_invalid": 0, "skip_overflow": 0}
        samples = []
        skipped = []
        for o in order:
            cand = groups[o]
            texts_set = {t for _, t, _ in cand}
            e0, _, info0 = cand[0]
            if len(texts_set) > 1:
                stats["skip_conflict"] += 1
                skipped.append({"original": o, "reason": "conflict", "scope": "module",
                                "variants": sorted(texts_set),
                                "indices": [i.get("idx") for _, _, i in cand]})
                continue
            t = next(iter(texts_set))
            if o in cross_conflict:
                stats["skip_conflict"] += 1
                skipped.append({"original": o, "reason": "conflict", "scope": "cross_module",
                                "variants": cross_conflict[o]})
                continue
            if o in EXCLUDE.get(mod, {}):
                stats["skip_invalid"] += 1
                skipped.append({"original": o, "reason": "excluded", "us": t,
                                "note": EXCLUDE[mod][o]})
                continue
            if not is_clean(t) or not has_cjk(t):
                stats["skip_invalid"] += 1
                skipped.append({"original": o, "reason": "invalid", "us": t, "info": info0})
                continue
            if not fits_box(mod, t, cfg):
                stats["skip_overflow"] += 1
                skipped.append({"original": o, "reason": "overflow", "us": t, "info": info0})
                continue

            old_rec = applied_by_orig.get(o)
            if old_rec is None:
                applied_by_orig[o] = (t, info0, [mod])
                cur = cache_by_orig.get(o)
                if cur is None or cur.get("status") != 200:
                    stats["missing"] += 1
                    samples.append(("MISSING", o, None, t))
                elif cur.get("translated") == t:
                    stats["same"] += 1
                else:
                    stats["changed"] += 1
                    samples.append(("CHANGED", o, cur.get("translated"), t))
            else:
                old_rec[2].append(mod)
                stats["same"] += 1
        report[mod] = {"stats": stats, "skipped": skipped}
        print(f"{mod:12s} entries={stats['entries']:4d} unique={stats['unique']:4d} "
              f"changed={stats['changed']:4d} same={stats['same']:4d} missing={stats['missing']:2d} "
              f"conflict={stats['skip_conflict']:2d} invalid={stats['skip_invalid']:2d} overflow={stats['skip_overflow']:2d}")
        for kind, o, old, new in samples[:8]:
            print(f"    [{kind}] {o[:28]!r} -> {new[:55]!r} (old={old!r})")
        if len(samples) > 8:
            print(f"    ... {len(samples) - 8} more")

    total = {"changed": 0, "same": 0, "missing": 0, "skip_conflict": 0,
             "skip_invalid": 0, "skip_overflow": 0}
    for mod, info in report.items():
        for k in ("skip_conflict", "skip_invalid", "skip_overflow"):
            total[k] += info["stats"][k]
    for o, (t, info, mods) in applied_by_orig.items():
        cur = cache_by_orig.get(o)
        if cur is None or cur.get("status") != 200:
            total["missing"] += 1
        elif cur.get("translated") == t:
            total["same"] += 1
        else:
            total["changed"] += 1
    print("CROSS-MODULE CONFLICTS:", len(cross_conflict))
    for o, vs in cross_conflict.items():
        print("  XMOD", repr(o), "variants=", vs)
    print("TOTAL", " ".join(f"{k}={v}" for k, v in total.items()))

    lexicon_updates = []
    for o, (t, info, mods) in applied_by_orig.items():
        for fp, data in lexicon_files.items():
            if o in data and data[o] != t:
                lexicon_updates.append({"file": fp.name, "original": o,
                                        "old": data[o], "new": t})

    if args.json_out:
        all_tables = {}
        for mod, rows in result.items():
            all_tables[mod] = [
                {"original": e["original"], "us": effective_text(mod, us), "skip_info": info,
                 "cache_old": (cache_by_orig.get(e["original"]) or {}).get("translated")}
                for e, us, info in rows
            ]
        Path(args.json_out).write_text(
            json.dumps({"report": report, "issues": issues, "tables": all_tables,
                        "cross_conflict": cross_conflict,
                        "lexicon_updates": lexicon_updates},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    if args.apply:
        if args.module:
            raise SystemExit("--apply 不支持 --module")
        changes = 0
        for o, (t, info, mods) in applied_by_orig.items():
            cur = cache_by_orig.get(o)
            if cur is None:
                cur = {"status": 200, "original": o, "translated": t}
                cache_data.append(cur)
                cache_by_orig[o] = cur
                changes += 1
            elif cur.get("status") != 200 or cur.get("translated") != t:
                cur["status"] = 200
                cur["translated"] = t
                changes += 1
        if changes:
            cache_path.write_text(json.dumps(cache_data, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
        lex_changed = 0
        dirty_files = set()
        for o, (t, info, mods) in applied_by_orig.items():
            for fp, data in lexicon_files.items():
                if o in data and data[o] != t:
                    data[o] = t
                    lex_changed += 1
                    dirty_files.add(fp)
        for fp in sorted(dirty_files):
            fp.write_text(json.dumps(lexicon_files[fp], ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
        print(f"applied: {changes} cache entries -> {cache_path}; {lex_changed} lexicon entries in {len(dirty_files)} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
