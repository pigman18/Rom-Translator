#!/usr/bin/env python3
# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档108: 全量剧情同步：4231 美版标签→4229 定位、日版 4157 条真实文本；BGE 语义嵌入+块内序列对齐，校验占位符/折行/未知控制码/同原文冲突后写入 3587 条。

"""红宝石剧情文本全量同步（美版红宝石汉化 → 日版红宝石 `剧情` 缓存）。

与试点脚本关系：
- 复用 `rsc_ruby_story_pilot.py` 的美版标签解析/US1.2 定位/PMRUS 解码/占位符校验。
- 按源文件（地图 `text.inc` 或 `data/text/*.inc`）分块；对每块用
  `BAAI/bge-small-zh-v1.5` 中文语义嵌入建立美版中文与日版旧译文的相似度，
  再做块内局部序列对齐（单调、允许两侧跳过）。块顺序在不同版本间可能不同，
  因此不能全局按地址硬对齐。
- 过滤：排除非剧情块/低覆盖块；占位符序列必须一致；折行后占位符不能丢失；
  同一原文映射到不同译文时整组跳过。

默认只报告；`--apply` 才写 `texts_translated.json`、lexicon 与 texts.json。
需要本地（或可下载）`BAAI/bge-small-zh-v1.5`（sentence-transformers）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rsc_ruby_story_pilot as pilot  # noqa: E402
from rt.text_wrap import wrap_text  # noqa: E402

# 红宝石 `剧情` 排序后前 4157 条是真实文本区；之后为训练家名/固定表/乱码。
JP_STORY_REAL = 4157

# 这些不是剧情对话（能力说明已是固定表模块；其余为 UI/示例/记录混合/简易聊天）。
EXCLUDED_BLOCKS = (
    "text/ability_descriptions.inc",
    "text/easy_chat/group_name_strings.inc",
    "text/type_names.inc",
    "text/save.inc",
    "text/sample_message.inc",
    "text/record_mix.inc",
)

ALIGN_BASE = 0.55
ALIGN_GAP = 0.15
ALIGN_MIN_SIM = 0.45
MIN_BLOCK_COVERAGE = 0.50
MIN_BLOCK_AVG_SIM = 0.60
EXTEND_MIN_SIM = 0.55
LOW_COVERAGE_MIN_SIM = 0.75
MODEL_NAME = "BAAI/bge-small-zh-v1.5"


def clean_text(s: str) -> str:
    if not s:
        return ""
    return re.sub(re.escape("\\") + r"+[0-9A-Za-z]{2,4}", "", s)


def block_rel(src: str) -> str:
    s = src.replace("\\", "/")
    return s.split("pokeruby/data/")[-1]


def extract_us_rows():
    us0 = pilot.US10.read_bytes()
    us12 = pilot.US12.read_bytes()
    cn = pilot.CN_ROM.read_bytes()
    single, double = pilot.load_charmap_preserve_space()
    rows = []
    skipped = Counter()
    for rank, (label, addr, src_file, us_src) in enumerate(pilot.parse_labels()):
        off0 = addr - 0x08000000
        ff = us0.find(b"\xff", off0, off0 + 4000)
        raw = us0[off0:ff + 1] if ff >= 0 else b""
        hits = []
        pos = 0
        while raw:
            j = us12.find(raw, pos)
            if j < 0:
                break
            hits.append(j)
            pos = j + 1
        if not hits:
            skipped["no_us12_hit"] += 1
            continue
        hit = min(hits, key=lambda h: abs(h - off0))
        txt, notes, eos, _ = pilot.decode_cn(cn, hit, single, double)
        rows.append({
            "rank": rank, "label": label, "src": src_file, "block": block_rel(src_file),
            "us0": addr, "us12": hit, "cn": txt, "notes": notes,
            "has_cjk": pilot.common.has_cjk(txt), "es": eos,
        })
    return rows, skipped


def local_align(S, idxs):
    """块内局部对齐：B 必须按序匹配子列，允许跳过 A/B；返回 (score, [(a,b)...])."""
    n = S.shape[1]
    prev = [0.0] * (n + 1)
    dirs = []
    best_val = 0.0
    best_i = best_j = 0
    for ii, ri in enumerate(idxs):
        sc = S[ri, :n].tolist()
        cur = [0.0] * (n + 1)
        drow = bytearray(n + 1)
        for j in range(1, n + 1):
            sim = sc[j - 1]
            rew = sim - ALIGN_BASE if sim > ALIGN_MIN_SIM else -1.0
            diag = prev[j - 1] + rew
            left = cur[j - 1] - ALIGN_GAP
            up = prev[j] - ALIGN_GAP
            v = diag
            dd = 1
            if left > v:
                v = left
                dd = 2
            if up > v:
                v = up
                dd = 3
            if v > 0:
                cur[j] = v
                drow[j] = dd
                if v > best_val:
                    best_val = v
                    best_i = ii + 1
                    best_j = j
        prev = cur
        dirs.append(drow)
    matches = []
    i, j = best_i, best_j
    while i > 0 and j > 0:
        dd = dirs[i - 1][j]
        if dd == 0:
            break
        if dd == 1:
            matches.append((idxs[i - 1], j - 1))
            i -= 1
            j -= 1
        elif dd == 2:
            j -= 1
        else:
            i -= 1
    matches.reverse()
    return best_val, matches


def extend_block_matches(S, idxs, ms, rows, jp_real):
    """按块内锚点偏移补全低相似度未匹配行（限高相似度且占位符一致、不撞目标）。"""
    matched = {a for a, _ in ms}
    used = {b for _, b in ms}
    md = dict(ms)
    out = list(ms)
    for k, i in enumerate(idxs):
        if i in matched:
            continue
        offset = None
        for kk in range(k - 1, -1, -1):
            if idxs[kk] in matched:
                offset = md[idxs[kk]] - idxs[kk]
                break
        if offset is None:
            for kk in range(k + 1, len(idxs)):
                if idxs[kk] in matched:
                    offset = md[idxs[kk]] - idxs[kk]
                    break
        if offset is None:
            continue
        j = i + offset
        if not (0 <= j < len(jp_real)) or j in used:
            continue
        if float(S[i, j]) < EXTEND_MIN_SIM:
            continue
        if pilot.placeholder_tokens(jp_real[j]["original"]) != pilot.placeholder_tokens(rows[i]["cn"]):
            continue
        out.append((i, j))
        used.add(j)
    out.sort(key=lambda x: x[0])
    return out


def write_json_preserving(path, data, minified=False):
    raw = path.read_text(encoding="utf-8")
    had_nl = raw.endswith("\n")
    if minified:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    else:
        indent = 2
        for line in raw.splitlines()[1:6]:
            m = re.match(r'^( +)\S', line)
            if m:
                indent = len(m.group(1))
                break
        text = json.dumps(data, ensure_ascii=False, indent=indent)
    if had_nl:
        text += "\n"
    path.write_bytes(text.encode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json-out", default="")
    ap.add_argument("--model", default=MODEL_NAME)
    args = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    from sentence_transformers import SentenceTransformer
    import numpy as np

    rows, extract_skips = extract_us_rows()
    texts = json.loads(pilot.TEXTS.read_text(encoding="utf-8"))
    story = sorted(
        [e for e in texts["entries"] if e["module"] == "剧情"],
        key=lambda e: int(e["address"], 16),
    )
    jp_real = story[:JP_STORY_REAL]
    cfg = texts.get("modules", {}).get("剧情", {})
    print(f"US rows={len(rows)} extract_skips={dict(extract_skips)} "
          f"JP story real={len(jp_real)} total={len(story)}")

    # 用当前缓存作为日版语义代理（试点/已同步条目与美版一致，利于稳定复现）
    cache_data = json.loads(pilot.CACHE.read_text(encoding="utf-8"))
    cache_by_orig = {x["original"]: x for x in cache_data}
    jp_texts = [clean_text(cache_by_orig.get(e["original"], {}).get("translated") or "") for e in jp_real]
    us_texts = [clean_text(r["cn"]) for r in rows]

    model = SentenceTransformer(args.model, device="cpu")
    Eu = model.encode(us_texts, batch_size=64, convert_to_numpy=True,
                      normalize_embeddings=True, show_progress_bar=False)
    Ej = model.encode(jp_texts, batch_size=64, convert_to_numpy=True,
                      normalize_embeddings=True, show_progress_bar=False)
    S = (Eu @ Ej.T).astype(np.float32)
    print(f"encoded US={Eu.shape} JP={Ej.shape}")

    blocks = defaultdict(list)
    for i, r in enumerate(rows):
        if r["has_cjk"] and not r["notes"] and r["es"]:
            blocks[r["block"]].append(i)

    block_report = []
    raw_pairs = []
    for blk, idxs in sorted(blocks.items()):
        val, ms = local_align(S, idxs)
        sims = [float(S[a, b]) for a, b in ms]
        avg = sum(sims) / len(sims) if sims else 0.0
        excluded = any(blk.endswith(suf) for suf in EXCLUDED_BLOCKS)
        raw_cov = len(ms) / len(idxs) if idxs else 0.0
        inc = (not excluded and raw_cov >= MIN_BLOCK_COVERAGE
               and avg >= MIN_BLOCK_AVG_SIM)
        raw_matched = len(ms)
        if inc:
            if raw_cov <= MIN_BLOCK_COVERAGE:
                ms = [(a, b) for a, b in ms if float(S[a, b]) >= LOW_COVERAGE_MIN_SIM]
            else:
                ms = extend_block_matches(S, idxs, ms, rows, jp_real)
            sims = [float(S[a, b]) for a, b in ms]
            avg = sum(sims) / len(sims) if sims else 0.0
            if not ms:
                inc = False
        block_report.append({
            "block": blk, "m": len(idxs), "raw_matched": raw_matched,
            "matched": len(ms), "score": float(val),
            "avg_sim": round(avg, 4), "included": bool(inc), "excluded_name": excluded,
        })
        if inc:
            raw_pairs.extend(ms)

    # 跨模块原文保护：同原文在非剧情模块也有条目时跳过
    mods_by_orig = defaultdict(set)
    for e in texts["entries"]:
        mods_by_orig[e["original"]].add(e["module"])

    valid = []
    skips = Counter()
    skip_detail = []
    for a, b in raw_pairs:
        t = rows[a]["cn"]
        jp = jp_real[b]["original"]
        label = rows[a]["label"]
        if not pilot.clean_cn(t):
            skips["not_clean"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "not_clean", "label": label})
            continue
        if pilot.placeholder_tokens(jp) != pilot.placeholder_tokens(t):
            skips["placeholder_mismatch"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "placeholder_mismatch", "label": label,
                                "jp_tokens": pilot.placeholder_tokens(jp),
                                "cn_tokens": pilot.placeholder_tokens(t)})
            continue
        wrapped = wrap_text(t, word_count=cfg.get("word_count") or 14,
                            wrap_pages=cfg.get("wrap_pages", True),
                            max_lines=cfg.get("max_lines"))
        if pilot.placeholder_tokens(wrapped) != pilot.placeholder_tokens(t):
            skips["wrap_token_lost"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "wrap_token_lost", "label": label})
            continue
        if mods_by_orig[jp] - {"剧情"}:
            skips["cross_module_collision"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "cross_module_collision", "label": label,
                                "modules": sorted(mods_by_orig[jp])})
            continue
        valid.append((a, b, t))

    by_orig = defaultdict(list)
    for a, b, t in valid:
        by_orig[jp_real[b]["original"]].append((a, b, t))

    targets = {}
    conflicts = []
    for o, lst in by_orig.items():
        variants = {t for _, _, t in lst}
        if len(variants) > 1:
            conflicts.append({"original": o, "pairs": [
                {"a": a, "b": b, "label": rows[a]["label"], "cn": t} for a, b, t in lst]})
            continue
        targets[o] = next(iter(variants))
    print("blocks=", len(block_report), "included=", sum(1 for b in block_report if b["included"]),
          "raw_pairs=", len(raw_pairs), "valid_pairs=", len(valid),
          "unique_orig=", len(targets), "conflicts=", len(conflicts),
          "skips=", dict(skips))
    for b in block_report:
        if not b["included"] or b["matched"] < b["m"] and "/maps/" in "/" + b["block"]:
            print(f"  BLOCK {b['block']} m={b['m']} matched={b['matched']} "
                  f"avg={b['avg_sim']} inc={b['included']} excl={b['excluded_name']}")

    # 映射明细（JP index -> US row / block）
    pair_records = []
    seen_idx = set()
    for o, lst in by_orig.items():
        if o not in targets:
            continue
        a, b, t = lst[0]
        if b in seen_idx:
            continue
        seen_idx.add(b)
        pair_records.append({
            "jp_index": b, "jp_addr": jp_real[b]["address"], "original": o,
            "us_index": a, "us_label": rows[a]["label"], "us_block": rows[a]["block"],
            "translated": targets[o], "sim": round(float(S[a, b]), 4),
            "status": "same" if (cache_by_orig.get(o) or {}).get("translated") == t else "changed",
        })

    # lexicon / texts.json 同步（防构建覆盖）
    lex_files = {}
    for fp in sorted(pilot.CACHE.parent.joinpath("lexicon").glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            lex_files[fp] = data
    lex_updates = []
    for o, t in targets.items():
        for fp, data in lex_files.items():
            if o in data and data[o] != t:
                lex_updates.append({"file": fp.name, "original": o, "old": data[o], "new": t})
    text_conflicts = []
    for e in texts.get("entries", []):
        if e.get("module") == "剧情" and e.get("original") in targets:
            tr = e.get("translated") or ""
            if tr.strip() and tr != targets[e["original"]]:
                text_conflicts.append({"original": e["original"], "old": tr,
                                       "new": targets[e["original"]]})

    changed = sum(1 for r in pair_records if r["status"] == "changed")
    same = sum(1 for r in pair_records if r["status"] == "same")
    print(f"pair_records={len(pair_records)} changed={changed} same={same} "
          f"lexicon_updates={len(lex_updates)} texts_conflicts={len(text_conflicts)}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "us_rows": len(rows), "jp_story_real": len(jp_real),
            "blocks": block_report, "raw_pairs": len(raw_pairs),
            "valid_pairs": len(valid), "unique_targets": len(targets),
            "changed": changed, "same": same, "skips": dict(skips),
            "conflicts": conflicts, "skip_detail": skip_detail,
            "lexicon_updates": lex_updates, "text_conflicts": text_conflicts,
            "pairs": pair_records,
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.apply:
        n_cache = n_lex = n_texts = 0
        for o, t in targets.items():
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
            write_json_preserving(pilot.CACHE, cache_data)
        dirty = set()
        for o, t in targets.items():
            for fp, data in lex_files.items():
                if o in data and data[o] != t:
                    data[o] = t
                    dirty.add(fp)
                    n_lex += 1
        for fp in sorted(dirty):
            write_json_preserving(fp, lex_files[fp])
        for e in texts.get("entries", []):
            if e.get("module") == "剧情" and e.get("original") in targets:
                tr = e.get("translated") or ""
                if tr.strip() and tr != targets[e["original"]]:
                    e["translated"] = targets[e["original"]]
                    n_texts += 1
        if n_texts:
            write_json_preserving(pilot.TEXTS, texts, minified=True)
        print(f"applied: cache={n_cache} lexicon={n_lex} texts={n_texts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
