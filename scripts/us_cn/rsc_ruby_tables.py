#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档106: 从美版汉化 ROM 提取固定表/指针表并按 `table_index`/地址映射写回 `texts_translated.json`；替换门槛：同原文全索引译文一致、解码有效含中文、折行不截断；冲突/超窗/无效保留旧译。

"""从《宝可梦红宝石美版汉化》提取固定表译文并同步到红宝石日版配置。

与蓝宝石脚本同一编码（2 字节大端 PMRUS 字形码 + PCS 控制/标点），
但红宝石参考 ROM 与日版文本表的地址/索引偏移不同，地址与映射均按本
ROM 实测定位。

用法：
    python scripts/us_cn/rsc_ruby_tables.py
    python scripts/us_cn/rsc_ruby_tables.py --json-out work/_rsc_ruby_report.json
    python scripts/us_cn/rsc_ruby_tables.py --apply
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "src"))
import rsc_sapphire_tables as common  # noqa: E402

DEFAULT_ROM = ROOT / "roms/translated/宝可梦红宝石美版汉化.gba"
DEFAULT_TEXTS = ROOT / "configs/POKEMON_RUBY_AXVJ00/translate/texts.json"
DEFAULT_CACHE = ROOT / "configs/POKEMON_RUBY_AXVJ00/translate/texts_translated.json"
SYM = ROOT / "tools/Pokemon_GBA_Font_Patch/symbols/pokeruby/pokeruby.sym"

# 实测 US Ruby 表地址（文件偏移）
US_SPECIES_BASE, US_SPECIES_STRIDE, US_SPECIES_COUNT = 0x1F7184, 11, 412
US_MOVES_BASE, US_MOVES_STRIDE, US_MOVES_COUNT = 0x1F8338, 13, 355
US_CLASSES_BASE, US_CLASSES_STRIDE, US_CLASSES_COUNT = 0x1F0220, 13, 58
US_ABILITIES_BASE, US_ABILITIES_STRIDE, US_ABILITIES_COUNT = 0x1FA260, 13, 78
US_TYPES_BASE, US_TYPES_STRIDE, US_TYPES_COUNT = 0x1F9888, 7, 18
US_NATURES_PTR = 0x3C1020
US_CONTEST_CAT_PTR = 0x3CAF8C
US_DEX_BASE, US_DEX_STRIDE, US_DEX_COUNT = 0x3B1874, 36, 387
US_DEX_DESC_P1, US_DEX_DESC_P2 = 0x10, 0x14
US_MOVE_DESC_PTR = 0x3C09F4
US_ABILITY_DESC_PTR = 0x1FA128
US_ITEMS_BASE, US_ITEMS_STRIDE = 0x3C5580, 44
US_ITEM_NAME_OFF, US_ITEM_DESC_PTR_OFF = 0, 0x14
US_DECOR_BASE, US_DECOR_STRIDE, US_DECOR_NAME_OFF = 0x3EB6E0, 32, 1
US_TRAINERS_BASE, US_TRAINERS_STRIDE, US_TRAINERS_NAME_OFF = 0x1F0514, 40, 4

US_MAP_SYM_DELTA = 0x1C

# 日版 Ruby 固定表/指针表锚点
JP_DEX_DESC_SPECIES1_SITE = 0x08384774  # 图鉴说明指针表：species1 槽位；stride 28
JP_DEX_STRIDE = 28
JP_ITEMS_BASE = 0x0839A648
JP_ITEM_STRIDE = 40
JP_ITEM_DESC_PTR_OFF = 0x10
JP_MAP_PTR_BASE = 0x083BEF70
JP_MAP_PTR_STRIDE = 8
JP_CLASS_BASE = 0x081C4A14
JP_CLASS_STRIDE = 11

EXCLUDE = {
    "特性名": {"ノーてんき": "美版把特性 ノーてんき 误译成性格名「乐天」，保留现译「无关天气」"},
}


def us_map_names(rom, single, double):
    rows = []
    for line in SYM.read_text(encoding="utf-8", errors="ignore").splitlines():
        if " sMapName_" not in line:
            continue
        parts = line.split()
        if len(parts) < 4:
            continue
        addr = int(parts[0], 16) + US_MAP_SYM_DELTA
        d = common.decode_ptr(rom, addr, single, double, limit=120)
        rows.append((parts[-1], addr, d))
    return rows


def build_extraction(rom, texts_by_mod, single, double):
    result = {}
    issues = []

    def add(mod, entry, text, info):
        result.setdefault(mod, []).append((entry, text, info))

    rows = common.extract_fixed(rom, US_SPECIES_BASE, US_SPECIES_STRIDE, US_SPECIES_COUNT, 0, single, double)
    for e in texts_by_mod.get("宝可梦名", []):
        ti = e["table_index"]
        d = rows[ti]
        add("宝可梦名", e, common.flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    rows = common.extract_fixed(rom, US_MOVES_BASE, US_MOVES_STRIDE, US_MOVES_COUNT, 0, single, double)
    for e in texts_by_mod.get("招式名", []):
        ti = e["table_index"]
        d = rows[ti + 1]
        add("招式名", e, common.flatten(d.text), {"idx": ti + 1, "eos": d.has_eos, "notes": d.notes})

    # 红宝石训练家职业表条目无 table_index：由地址按 stride 求索引
    rows = common.extract_fixed(rom, US_CLASSES_BASE, US_CLASSES_STRIDE, US_CLASSES_COUNT, 0, single, double)
    for e in texts_by_mod.get("训练家名", []):
        num = int(e["address"], 16) - JP_CLASS_BASE
        if num < 0 or num % JP_CLASS_STRIDE:
            issues.append(f"训练家名 地址不整除 {e['address']}")
            continue
        ti = num // JP_CLASS_STRIDE
        d = rows[ti]
        add("训练家名", e, common.flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    rows = common.extract_fixed(rom, US_ABILITIES_BASE, US_ABILITIES_STRIDE, US_ABILITIES_COUNT, 0, single, double)
    for e in texts_by_mod.get("特性名", []):
        ti = e["table_index"]
        d = rows[ti + 1]
        add("特性名", e, common.flatten(d.text), {"idx": ti + 1, "eos": d.has_eos, "notes": d.notes})

    rows = common.extract_fixed(rom, US_TYPES_BASE, US_TYPES_STRIDE, US_TYPES_COUNT, 0, single, double)
    for e in texts_by_mod.get("属性名", []):
        ti = e["table_index"]
        d = rows[ti]
        add("属性名", e, common.flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("性格名", []):
        ti = e["table_index"]
        ptr = common.read_u32(rom, US_NATURES_PTR + ti * 4)
        d = common.decode_ptr(rom, ptr, single, double, 80)
        add("性格名", e, common.flatten(d.text), {"idx": ti, "ptr": f"{ptr:08X}", "notes": d.notes})

    contest_map = {"うつくしい": 1, "かわいい": 2, "かしこい": 3, "たくましい": 4}
    for e in texts_by_mod.get("属性名-华丽大赛", []):
        orig = e["original"]
        idx = contest_map.get(orig)
        if idx is None:
            issues.append(f"属性名-华丽大赛 未知原文 {orig!r}")
            continue
        ptr = common.read_u32(rom, US_CONTEST_CAT_PTR + idx * 4)
        d = common.decode_ptr(rom, ptr, single, double, 60)
        add("属性名-华丽大赛", e, common.flatten(d.text), {"idx": idx, "ptr": f"{ptr:08X}", "notes": d.notes})

    dex_rows = common.extract_fixed(rom, US_DEX_BASE, US_DEX_STRIDE, US_DEX_COUNT, 0, single, double, limit=12)
    for e in texts_by_mod.get("图鉴分类名", []):
        ti = e["table_index"]
        d = dex_rows[ti]
        add("图鉴分类名", e, common.flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("图鉴说明", []):
        species = None
        for p in e.get("pointer_sources") or []:
            site = int(p, 16)
            num = site - JP_DEX_DESC_SPECIES1_SITE
            if num >= 0 and num % JP_DEX_STRIDE == 0:
                sp = 1 + num // JP_DEX_STRIDE
                if 1 <= sp <= 386:
                    species = sp
                    break
        if species is None:
            issues.append(f"图鉴说明 无有效指针槽 {e['original'][:20]!r}")
            continue
        off = US_DEX_BASE + species * US_DEX_STRIDE
        p1 = common.read_u32(rom, off + US_DEX_DESC_P1)
        p2 = common.read_u32(rom, off + US_DEX_DESC_P2)
        d1 = common.decode_ptr(rom, p1, single, double, 300)
        d2 = common.decode_ptr(rom, p2, single, double, 300)
        full = common.flatten(d1.text) + common.flatten(d2.text)
        add("图鉴说明", e, full, {"species": species, "p1": f"{p1:08X}", "p2": f"{p2:08X}", "notes": d1.notes + d2.notes})

    for e in texts_by_mod.get("招式说明", []):
        ti = e["table_index"]
        ptr = common.read_u32(rom, US_MOVE_DESC_PTR + ti * 4)
        d = common.decode_ptr(rom, ptr, single, double, 300)
        add("招式说明", e, common.flatten(d.text), {"idx": ti, "ptr": f"{ptr:08X}", "notes": d.notes})

    for e in texts_by_mod.get("特性说明", []):
        ti = e["table_index"]
        ptr = common.read_u32(rom, US_ABILITY_DESC_PTR + ti * 4)
        d = common.decode_ptr(rom, ptr, single, double, 300)
        add("特性说明", e, common.flatten(d.text), {"idx": ti, "ptr": f"{ptr:08X}", "notes": d.notes})

    for e in texts_by_mod.get("道具名", []):
        ti = e["table_index"]
        d = common.decode_at(rom, US_ITEMS_BASE + ti * US_ITEMS_STRIDE + US_ITEM_NAME_OFF, 16, single, double)
        add("道具名", e, common.flatten(d.text), {"idx": ti, "eos": d.has_eos, "notes": d.notes})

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
            ptr = common.read_u32(rom, US_ITEMS_BASE + idx * US_ITEMS_STRIDE + US_ITEM_DESC_PTR_OFF)
            d = common.decode_ptr(rom, ptr, single, double, 300)
            texts.append((idx, common.flatten(d.text), d.notes, ptr))
        uniq = sorted({t[1] for t in texts})
        if len(uniq) != 1:
            issues.append(f"道具说明 多槽译文不一致 idxs={idxs[:6]} texts={uniq[:3]}")
        idx, txt, notes, ptr = texts[0]
        add("道具说明", e, txt, {"items": idxs, "ptr": f"{ptr:08X}", "notes": notes})

    for e in texts_by_mod.get("秘密基地装饰名", []):
        ti = e["table_index"]
        d = common.decode_at(rom, US_DECOR_BASE + (ti + 1) * US_DECOR_STRIDE + US_DECOR_NAME_OFF,
                             16, single, double)
        add("秘密基地装饰名", e, common.flatten(d.text), {"idx": ti + 1, "eos": d.has_eos, "notes": d.notes})

    for e in texts_by_mod.get("训练家个人名", []):
        ti = e["table_index"]
        d = common.decode_at(rom, US_TRAINERS_BASE + (ti + 1) * US_TRAINERS_STRIDE + US_TRAINERS_NAME_OFF,
                             12, single, double)
        add("训练家个人名", e, common.flatten(d.text), {"idx": ti + 1, "eos": d.has_eos, "notes": d.notes})

    us_maps = us_map_names(rom, single, double)
    us_map_seq = [common.flatten(d.text) for _, _, d in us_maps]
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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(DEFAULT_ROM))
    ap.add_argument("--texts", default=str(DEFAULT_TEXTS))
    ap.add_argument("--cache", default=str(DEFAULT_CACHE))
    ap.add_argument("--lexicon-dir", default="")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json-out", default="")
    ap.add_argument("--module", default="")
    args = ap.parse_args()

    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    rom = Path(args.rom).read_bytes()
    single, double = common.load_charmap()
    texts, by_mod = common.load_texts(Path(args.texts))
    result, issues = build_extraction(rom, by_mod, single, double)
    modules_cfg = texts.get("modules", {})
    cache_path = Path(args.cache)
    lex_dir = Path(args.lexicon_dir) if args.lexicon_dir else (cache_path.parent / "lexicon")
    cache_data = json.loads(cache_path.read_text(encoding="utf-8"))
    cache_by_orig = {x["original"]: x for x in cache_data}
    lexicon_files = common.load_lexicon(lex_dir)

    print(f"ROM: {Path(args.rom).name} ({len(rom)} B)")
    print(f"extract issues: {len(issues)}")
    for it in issues[:20]:
        print("  ISSUE:", it)

    raw_by_orig = {}
    for mod, rows in result.items():
        for e, us, info in rows:
            t = common.effective_text(mod, us)
            if common.is_clean(t) and common.has_cjk(t):
                raw_by_orig.setdefault(e["original"], []).append(t)
    cross_conflict = {o: sorted(set(ts)) for o, ts in raw_by_orig.items() if len(set(ts)) > 1}

    report = {}
    applied_by_orig = {}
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
            groups[o].append((e, common.effective_text(mod, us), info))
        cfg = modules_cfg.get(mod, {})
        stats = {"entries": len(rows), "unique": len(order), "changed": 0, "same": 0, "missing": 0,
                 "skip_conflict": 0, "skip_invalid": 0, "skip_overflow": 0}
        samples = []
        skipped = []
        for o in order:
            cand = groups[o]
            valid = [t for _, t, _ in cand if common.is_clean(t) and common.has_cjk(t)]
            texts_set = set(valid)
            e0, _, info0 = cand[0]
            if not texts_set:
                stats["skip_invalid"] += 1
                skipped.append({"original": o, "reason": "invalid",
                                "us": [t for _, t, _ in cand], "info": info0})
                continue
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
                skipped.append({"original": o, "reason": "excluded", "us": t, "note": EXCLUDE[mod][o]})
                continue
            if not common.is_clean(t) or not common.has_cjk(t):
                stats["skip_invalid"] += 1
                skipped.append({"original": o, "reason": "invalid", "us": t, "info": info0})
                continue
            if not common.fits_box(mod, t, cfg):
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
                lexicon_updates.append({"file": fp.name, "original": o, "old": data[o], "new": t})

    if args.json_out:
        all_tables = {}
        for mod, rows in result.items():
            all_tables[mod] = [
                {"original": e["original"], "us": common.effective_text(mod, us), "skip_info": info,
                 "cache_old": (cache_by_orig.get(e["original"]) or {}).get("translated")}
                for e, us, info in rows
            ]
        Path(args.json_out).write_text(
            json.dumps({"report": report, "issues": issues, "tables": all_tables,
                        "cross_conflict": cross_conflict, "lexicon_updates": lexicon_updates},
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
        # texts.json entries 的非空 translated 会在构建阶段被 _harvest_into_cache
        # 回写缓存（会盖掉刚写入的缓存值），同步更新这些字段。
        texts_path = Path(args.texts)
        texts_changed = 0
        for e in texts.get("entries", []):
            o = e.get("original")
            if e.get("module") in result and o in applied_by_orig:
                tr = e.get("translated") or ""
                if tr.strip():
                    t = applied_by_orig[o][0]
                    if tr != t:
                        e["translated"] = t
                        texts_changed += 1
        if texts_changed:
            texts_path.write_text(
                json.dumps(texts, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
        print(f"applied: {changes} cache entries -> {cache_path}; {lex_changed} lexicon entries in {len(dirty_files)} file(s); {texts_changed} texts.json translated fields")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
