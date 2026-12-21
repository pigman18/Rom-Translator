#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档107: 美版剧情前 200 条按地址排序对齐日版 `剧情` 缓存；要求占位符序列一致且 `wrap_text` 后不丢占位符，本轮写入 194 条、跳过 5 条。

"""红宝石剧情文本同步试点：美版红宝石汉化 ROM → 日版红宝石剧情缓存。

步骤：
1. 解析 tools/pokeruby/data/{maps/**/text.inc,text/*.inc} 的文本标签（按 US 1.0 地址排序）。
2. US 1.0 地址处的原始字节串在 US 1.2 原版 ROM 中定位（汉化 ROM 基于 US 1.2 文本布局）。
3. 在红宝石美版汉化 ROM 的同一 US 1.2 地址解出中文（FF 截止，原位替换）。
4. 与日版红宝石 texts.json 的 `剧情` 条目按地址排序逐条对应（试点范围默认前 200 条）。
5. 占位符序列与原文一致、含中文且无未知控制码的条目才写入缓存；同时同步 lexicon
   与 texts.json 中会覆盖缓存的字段。

默认只报告；`--apply` 才写配置。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsc_sapphire_tables as common  # noqa: E402
from rt.text_wrap import wrap_text  # noqa: E402

US10 = ROOT / "roms/origin/Pokemon Ruby Version(US).gba"
US12 = ROOT / "roms/origin/Pokemon Ruby Version 1.2(US).gba"
CN_ROM = ROOT / "roms/translated/宝可梦红宝石美版汉化.gba"
TEXTS = ROOT / "configs/POKEMON_RUBY_AXVJ00/translate/texts.json"
CACHE = ROOT / "configs/POKEMON_RUBY_AXVJ00/translate/texts_translated.json"
CHARMAP = ROOT / "configs/POKEMON_RUBY_AXVJ00/charmap.txt"
BATCH = 0x10


def load_charmap_preserve_space():
    single = {}
    double = {}
    for raw in CHARMAP.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.rstrip("\r\n")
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


def decode_cn(rom, off, single, double, limit=4000):
    """解 RSC 美版汉化 2 字节大端 + PCS 串；返回 (文本, notes, 是否 FF 结束, 长度)。"""
    out = []
    notes = []
    i = off
    end = min(len(rom), off + limit)
    while i < end:
        b = rom[i]
        if b == 0xFF:
            return "".join(out), notes, True, i - off + 1
        if b == 0xFE:
            out.append("\\n")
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
                notes.append(f"FC{arg:02X}")
                out.append(f"{{FC{arg:02X}}}")
                i += 2
                continue
            notes.append("FC_TRUNC")
            i += 1
            continue
        if b == 0xFD:
            if i + 1 < end:
                out.append("\\%02X" % rom[i + 1])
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
        if b in single:
            out.append(single[b])
            i += 1
            continue
        notes.append(f"?{b:02X}")
        out.append(f"<{b:02X}>")
        i += 1
    return "".join(out), notes, False, end - off


def parse_labels():
    labels = []
    files = list((ROOT / "tools/pokeruby/data/maps").rglob("text.inc"))
    files += list((ROOT / "tools/pokeruby/data/text").rglob("*.inc"))
    for p in files:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        ms = list(re.finditer(r"^([A-Za-z_][A-Za-z0-9_]*)::?\s*@\s*([0-9A-Fa-f]{6,8})\s*$", txt, re.M))
        for idx, m in enumerate(ms):
            end = ms[idx + 1].start() if idx + 1 < len(ms) else len(txt)
            block = txt[m.end():end]
            strs = re.findall(r'\.string\s+"(.*)"', block)
            if strs:
                labels.append((m.group(1), int(m.group(2), 16), str(p.relative_to(ROOT)), "".join(strs)))
    return sorted(labels, key=lambda x: x[1])


def write_json_preserving(path, data, minified=False):
    raw = path.read_text(encoding="utf-8")
    had_nl = raw.endswith("\\n")
    if minified:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    else:
        indent = 2
        for line in raw.splitlines()[1:3]:
            m = re.match(r'^( +)"', line)
            if m:
                indent = len(m.group(1))
                break
        text = json.dumps(data, ensure_ascii=False, indent=indent)
    if had_nl:
        text += "\\n"
    path.write_bytes(text.encode("utf-8"))


def clean_cn(s):
    if not s or "<" in s or ">" in s or "{FC" in s or "{FD" in s:
        return False
    x = s.replace("\\n", "").replace("\\p", "").replace("\\l", "")
    x = re.sub(r"\\[0-9A-Fa-f]{2}", "", x)
    return "\\" not in x


def placeholder_tokens(s):
    # 排除格式控制 \n \p \l；只比较占位符/控制码（\\02、\\CCxxxx 等）
    return re.findall(r"\\CC[0-9A-Fa-f]{4}|\\[0-9A-Fa-f]{2}", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    us0 = US10.read_bytes()
    us12 = US12.read_bytes()
    cn = CN_ROM.read_bytes()
    single, double = load_charmap_preserve_space()
    labels = parse_labels()
    texts = json.loads(TEXTS.read_text(encoding="utf-8"))
    cache_data = json.loads(CACHE.read_text(encoding="utf-8"))
    cache_by_orig = {x["original"]: x for x in cache_data}
    jp_story = sorted(
        [e for e in texts["entries"] if e["module"] == "剧情"],
        key=lambda e: int(e["address"], 16),
    )
    cfg = texts.get("modules", {}).get("剧情", {})

    rows = []
    skipped = Counter()
    changed = same = missing = 0
    for rank in range(min(args.limit, len(labels), len(jp_story))):
        label, us0_addr, src_file, us_src = labels[rank]
        jp_entry = jp_story[rank]
        jp_orig = jp_entry["original"]
        off0 = us0_addr - 0x08000000
        ff = us0.find(b"\xff", off0, off0 + 4000)
        us_raw = us0[off0:ff + 1] if ff >= 0 else b""
        # US1.0 原串在 US1.2 中定位；重复串取离原地址最近的命中
        hits = []
        pos = 0
        while us_raw:
            j = us12.find(us_raw, pos)
            if j < 0:
                break
            hits.append(j)
            pos = j + 1
        if not hits:
            skipped["no_us12_hit"] += 1
            rows.append({"rank": rank, "label": label, "reason": "no_us12_hit"})
            continue
        us12_off = min(hits, key=lambda h: abs(h - off0))
        cn_text, notes, eos, cn_len = decode_cn(cn, us12_off, single, double)
        rec = {
            "rank": rank, "label": label, "source_file": src_file,
            "us0_addr": f"0x{us0_addr:08X}", "us12_off": f"0x{us12_off:08X}",
            "jp_addr": jp_entry["address"], "original": jp_orig,
            "us_cn": cn_text, "notes": notes, "us12_hits": len(hits),
            "us_src_en": us_src,
        }
        reason = None
        if not eos:
            reason = "no_eos"
        elif notes:
            reason = "decode_notes"
        elif not common.has_cjk(cn_text):
            reason = "no_cjk"
        elif placeholder_tokens(jp_orig) != placeholder_tokens(cn_text):
            reason = "placeholder_mismatch"
            rec["jp_tokens"] = placeholder_tokens(jp_orig)
            rec["cn_tokens"] = placeholder_tokens(cn_text)
        elif not clean_cn(cn_text):
            reason = "not_clean"
        if reason:
            skipped[reason] += 1
            rec["skip_reason"] = reason
            rows.append(rec)
            continue
        # 用管道同款 wrap 检查占位符未被吞掉
        wrapped = wrap_text(cn_text, word_count=cfg.get("word_count") or 14,
                            wrap_pages=cfg.get("wrap_pages", True),
                            max_lines=cfg.get("max_lines"))
        if placeholder_tokens(wrapped) != placeholder_tokens(cn_text):
            skipped["wrap_token_lost"] += 1
            rec["skip_reason"] = "wrap_token_lost"
            rows.append(rec)
            continue
        rec["target"] = cn_text
        cur = cache_by_orig.get(jp_orig)
        if cur is None or cur.get("status") != 200:
            missing += 1
            rec["status"] = "MISSING"
        elif cur.get("translated") == cn_text:
            same += 1
            rec["status"] = "SAME"
        else:
            changed += 1
            rec["status"] = "CHANGED"
        rows.append(rec)

    kept = [r for r in rows if r.get("target") and r.get("status") in ("CHANGED", "SAME", "MISSING")]
    print(f"pilot limit={args.limit} rows={len(rows)} kept={len(kept)} "
          f"changed={changed} same={same} missing={missing} skipped={dict(skipped)}")
    for r in rows:
        if r.get("skip_reason"):
            print("  SKIP", r["rank"], r["label"], r["skip_reason"],
                  r.get("jp_tokens"), r.get("cn_tokens"), r.get("notes"))
    # 打印前 20 与跳过样例，便于人工核对
    for r in kept[:20]:
        print(f"  [{r['rank']:3d}] {r['label']} {r['status']} JP={r['original'][:28]!r} -> {r['target'][:55]!r}")

    # lexicon / texts.json 会被构建覆盖的检查
    lex_dir = CACHE.parent / "lexicon"
    lex_files = {}
    for fp in sorted(lex_dir.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            lex_files[fp] = data
    kept_targets = {}
    for r in kept:
        o = r["original"]
        if o not in kept_targets:
            kept_targets[o] = r["target"]
    lex_updates = []
    for o, t in kept_targets.items():
        for fp, data in lex_files.items():
            if o in data and data[o] != t:
                lex_updates.append({"file": fp.name, "original": o, "old": data[o], "new": t})
    texts_nonempty = [
        e for e in texts.get("entries", [])
        if e.get("module") == "剧情" and e.get("original") in kept_targets
        and (e.get("translated") or "").strip()
        and e.get("translated") != kept_targets[e.get("original")]
    ]
    print(f"lexicon_updates={len(lex_updates)} texts_nonempty_conflicts={len(texts_nonempty)}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "limit": args.limit, "kept": len(kept), "changed": changed,
            "same": same, "missing": missing, "skipped": dict(skipped),
            "rows": rows, "lexicon_updates": lex_updates,
            "texts_nonempty_conflicts": [
                {"original": e["original"], "old": e["translated"],
                 "new": kept_targets[e["original"]]} for e in texts_nonempty
            ],
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.apply:
        n_cache = n_lex = n_texts = 0
        for o, t in kept_targets.items():
            cur = cache_by_orig.get(o)
            if cur is None:
                cur = {"status": 200, "original": o, "translated": t}
                cache_data.append(cur)
                cache_by_orig[o] = cur
                n_cache += 1
            elif cur.get("status") != 200 or cur.get("translated") != t:
                cur["status"] = 200
                cur["translated"] = t
                n_cache += 1
        if n_cache:
            CACHE.write_text(json.dumps(cache_data, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        dirty = set()
        for o, t in kept_targets.items():
            for fp, data in lex_files.items():
                if o in data and data[o] != t:
                    data[o] = t
                    dirty.add(fp)
                    n_lex += 1
        for fp in sorted(dirty):
            fp.write_text(json.dumps(lex_files[fp], ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
        for e in texts.get("entries", []):
            if e.get("module") == "剧情" and e.get("original") in kept_targets and (e.get("translated") or "").strip():
                t = kept_targets[e["original"]]
                if e.get("translated") != t:
                    e["translated"] = t
                    n_texts += 1
        if n_texts:
            write_json_preserving(TEXTS, texts, minified=True)
        print(f"applied: cache={n_cache} lexicon={n_lex} texts={n_texts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
