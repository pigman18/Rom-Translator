#!/usr/bin/env python3
"""蓝宝石剧情文本全量同步（美版蓝宝石汉化 ROM → 日版蓝宝石 `剧情` 缓存）。

流程：
1. 从 RSC 汉化蓝宝石 ROM 中提取中文剧情串：4 字节指针目标 + 紧跟在 0xFF
   终止符后的文本起点（覆盖无指针引用的 data/text 文本），按文本质量在重叠
   候选中择优，过滤存档/示例/记录混合等非剧情区与乱码。
2. 以 `BAAI/bge-small-zh-v1.5` 计算美版中文与日版旧译文（缓存代理）的相似度。
3. 先用高阈值全局 DP 取顺序锚点，再按锚点区间等长直接对应 / 不等长局部 DP
   填充；剔除越序共享行（直接最佳匹配明显更高且目标为重复/多指针文本）后重对齐。
4. 校验占位符序列、折行后占位符保留、解码文本合法、跨模块同原文保护；同原文
   多个不同译文整组跳过。
5. 默认只报告；`--apply` 写 `texts_translated.json`、同步 lexicon 与
   `texts.json` 中会覆盖缓存的非空 translated 字段。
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
from rt.text_wrap import wrap_text  # noqa: E402

CN_ROM = ROOT / "roms/translated/宝可梦 蓝宝石 中文名 日版风格[RSC汉化组].gba"
TEXTS = ROOT / "configs/POKEMON_SAPP_AXPJ00/translate/texts.json"
CACHE = ROOT / "configs/POKEMON_SAPP_AXPJ00/translate/texts_translated.json"
CHARMAP = ROOT / "configs/POKEMON_SAPP_AXPJ00/charmap.txt"
RUBY_CACHE = ROOT / "configs/POKEMON_RUBY_AXVJ00/translate/texts_translated.json"

JP_STORY_REAL = 4149
LO, HI = 0x1642E0, 0x1C7200
EXCLUDED_INTERVALS = (
    (0x1A0820, 0x1A099C),  # sample_message / record_mix
    (0x1C5300, 0x1C5510),  # Braille 数据区
    (0x1C6C00, 0x1C6D20),  # save.inc
)

ALIGN_BASE = 0.55
ALIGN_GAP = 0.15
ALIGN_MIN_SIM = 0.45
ANCHOR_BASE = 0.78
ANCHOR_GAP = 0.04
ANCHOR_MIN_SIM = 0.66
SUSPECT_SIM_DIFF = 0.15
SUSPECT_MAX_SIM = 0.80
MODEL_NAME = "BAAI/bge-small-zh-v1.5"

ESCAPE_RE = re.compile(re.escape("\\") + r"(?:CC[0-9A-Fa-f]{4}|[0-9A-Za-z]{1,4})")


def load_charmap():
    single, double = {}, {}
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


def decode(rom, off, single, double, limit=6000):
    out, notes = [], []
    i, end = off, min(len(rom), off + limit)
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
                notes.append("FC%02X" % rom[i + 1])
                out.append("{FC%02X}" % rom[i + 1])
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
        notes.append("?%02X" % b)
        out.append("<%02X>" % b)
        i += 1
    return "".join(out), notes, False, 0


def has_cjk(s):
    return any("一" <= c <= "鿿" for c in s)


def valid_text_chars(s):
    for ch in s:
        o = ord(ch)
        if ch.isascii():
            continue
        if 0x4E00 <= o <= 0x9FFF or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF:
            continue
        if 0x2000 <= o <= 0x206F or 0x2190 <= o <= 0x21FF:
            continue
        if ch in "♂♀×÷±°♪♫★☆·¥":
            continue
        return False
    return True


def reference_chars():
    """固定参考字符集（Ruby 译文），避免写回后再跑时稀有字过滤漂移。"""
    chars = set()
    if RUBY_CACHE.is_file():
        for x in json.loads(RUBY_CACHE.read_text(encoding="utf-8")):
            chars.update(x.get("translated") or "")
    return chars


def extract_rows():
    rom = CN_ROM.read_bytes()
    L = len(rom)
    import numpy as np

    ptrs = set()
    for sh in range(4):
        arr = np.frombuffer(rom, dtype="<u4", count=(L - sh) // 4, offset=sh)
        vals = arr[(arr >= 0x08000000) & (arr < 0x08400000)]
        ptrs.update(int(v - 0x08000000) for v in vals)
    ptr_only = set(ptrs)
    # 无指针引用的 data/text 文本紧随原 FF 终止符之后。
    for off in range(max(LO, 1), HI + 1):
        if rom[off - 1] == 0xFF:
            ptrs.add(off)
    single, double = load_charmap()
    ref_chars = reference_chars()
    raw = []
    for off in sorted(ptrs):
        if not (LO <= off <= HI):
            continue
        if any(a <= off < b for a, b in EXCLUDED_INTERVALS):
            continue
        s, notes, eos, ln = decode(rom, off, single, double)
        if not eos or notes or not s or len(s) < 2 or not has_cjk(s):
            continue
        if "<" in s or ">" in s or "{" in s or "}" in s:
            continue
        if not valid_text_chars(s):
            continue
        if off not in ptr_only:
            stripped = ESCAPE_RE.sub("", s)
            if re.search(r"[A-Za-z]", stripped):
                continue
            if any("一" <= c <= "鿿" and c not in ref_chars for c in s):
                continue
        raw.append((off, s, ln))

    def quality(s):
        cjk = sum(1 for c in s if "一" <= c <= "鿿")
        rare = sum(1 for c in s if "一" <= c <= "鿿" and c not in ref_chars)
        stripped = ESCAPE_RE.sub("", s)
        lower = sum(1 for c in stripped if "a" <= c <= "z")
        return cjk * 1.0 + len(s) * 0.05 - rare * 20.0 - lower * 20.0

    picked, spans = [], []
    for idx in sorted(range(len(raw)), key=lambda i: -quality(raw[i][1])):
        off, s, ln = raw[idx]
        end = off + ln
        if any(not (end <= a or off >= b) for a, b in spans):
            continue
        picked.append((off, s, ln))
        spans.append((off, end))
    picked.sort()
    return [{"addr": off, "label": "CN_%06X" % off, "cn": s, "len": ln}
            for off, s, ln in picked]


def clean_text(s):
    return ESCAPE_RE.sub("", s or "")


def strict_anchors(S):
    M, N = S.shape
    base, gap, minsim = ANCHOR_BASE, ANCHOR_GAP, ANCHOR_MIN_SIM
    prev = [-gap * j for j in range(N + 1)]
    dirs = []
    for i in range(M):
        row = S[i].tolist()
        cur = [0.0] * (N + 1)
        cur[0] = -gap * (i + 1)
        drow = bytearray(N + 1)
        for j in range(1, N + 1):
            sim = row[j - 1]
            rew = sim - base if sim > minsim else -1.0
            diag = prev[j - 1] + rew
            left = cur[j - 1] - gap
            up = prev[j] - gap
            v = diag
            dd = 1
            if left > v:
                v = left
                dd = 2
            if up > v:
                v = up
                dd = 3
            cur[j] = v
            drow[j] = dd
        prev = cur
        dirs.append(drow)
    ms = []
    i, j = M, N
    while i > 0 and j > 0:
        dd = dirs[i - 1][j]
        if dd == 1:
            ms.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dd == 2:
            j -= 1
        else:
            i -= 1
    ms.reverse()
    return ms


def align_rect(S, rr, cc):
    R, C = len(rr), len(cc)
    if not R or not C:
        return []
    if R == C:
        return [(rr[k], cc[k]) for k in range(R)]
    base, gap, minsim = ALIGN_BASE, ALIGN_GAP, ALIGN_MIN_SIM
    prev = [-gap * j for j in range(C + 1)]
    dirs = []
    for ii, ri in enumerate(rr):
        row = S[ri]
        cur = [0.0] * (C + 1)
        cur[0] = -gap * (ii + 1)
        drow = bytearray(C + 1)
        for j in range(1, C + 1):
            sim = float(row[cc[j - 1]])
            rew = sim - base if sim > minsim else -1.0
            diag = prev[j - 1] + rew
            left = cur[j - 1] - gap
            up = prev[j] - gap
            v = diag
            dd = 1
            if left > v:
                v = left
                dd = 2
            if up > v:
                v = up
                dd = 3
            cur[j] = v
            drow[j] = dd
        prev = cur
        dirs.append(drow)
    ms = []
    i, j = R, C
    while i > 0 and j > 0:
        dd = dirs[i - 1][j]
        if dd == 1:
            ms.append((rr[i - 1], cc[j - 1]))
            i -= 1
            j -= 1
        elif dd == 2:
            j -= 1
        else:
            i -= 1
    ms.reverse()
    return ms


def fill_from_anchors(S, anchors):
    M, N = S.shape
    ext = [(-1, -1)] + list(anchors) + [(M, N)]
    ms = []
    for k in range(len(ext) - 1):
        la, lb = ext[k]
        ra, rb = ext[k + 1]
        ms.extend(align_rect(S, list(range(la + 1, ra)), list(range(lb + 1, rb))))
    ms.extend(anchors)
    ms.sort()
    return ms


def suspect_rows(S, ms, jp_real, story):
    orig_count = Counter(e["original"] for e in jp_real)
    ptr_count = [len(e.get("pointer_sources") or []) for e in story]
    suspects = set()
    for a, b in ms:
        row = S[a]
        jb = int(row.argmax())
        if jb == b:
            continue
        bv = float(row[jb])
        mv = float(row[b])
        if bv - mv >= SUSPECT_SIM_DIFF and mv < SUSPECT_MAX_SIM:
            if orig_count[jp_real[jb]["original"]] > 1 or ptr_count[jb] > 1:
                suspects.add(a)
    return suspects


def placeholder_tokens(s):
    return re.findall(r"\\CC[0-9A-Fa-f]{4}|\\[0-9A-Fa-f]{2}", s)


def clean_cn(s):
    if not s or "<" in s or ">" in s or "{FC" in s or "{FD" in s:
        return False
    x = s.replace("\\n", "").replace("\\p", "").replace("\\l", "")
    x = re.sub(r"\\[0-9A-Fa-f]{2}", "", x)
    return "\\" not in x


def write_json_preserving(path: Path, data, minified=False):
    raw = path.read_bytes()
    raw_text = raw.decode("utf-8")
    crlf = b"\r\n" in raw
    had_nl = raw.endswith(b"\n")
    if minified:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    else:
        indent = 2
        for line in raw_text.splitlines()[1:6]:
            m = re.match(r"^( +)\S", line)
            if m:
                indent = len(m.group(1))
                break
        text = json.dumps(data, ensure_ascii=False, indent=indent)
    if crlf:
        text = text.replace("\n", "\r\n")
    if had_nl:
        text += "\r\n" if crlf else "\n"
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

    import numpy as np
    from sentence_transformers import SentenceTransformer

    rows = extract_rows()
    texts = json.loads(TEXTS.read_text(encoding="utf-8"))
    story = sorted([e for e in texts["entries"] if e["module"] == "剧情"],
                   key=lambda e: int(e["address"], 16))
    jp_real = story[:JP_STORY_REAL]
    cfg = texts.get("modules", {}).get("剧情", {})
    cache_data = json.loads(CACHE.read_text(encoding="utf-8"))
    cache_by_orig = {x["original"]: x for x in cache_data}
    print(f"US rows={len(rows)} JP story real={len(jp_real)} total={len(story)}")

    model = SentenceTransformer(args.model, device="cpu")
    us_texts = [clean_text(r["cn"]) for r in rows]
    jp_texts = [clean_text((cache_by_orig.get(e["original"]) or {}).get("translated") or "")
                for e in jp_real]
    Eu = model.encode(us_texts, batch_size=64, convert_to_numpy=True,
                      normalize_embeddings=True, show_progress_bar=False)
    Ej = model.encode(jp_texts, batch_size=64, convert_to_numpy=True,
                      normalize_embeddings=True, show_progress_bar=False)
    S = (Eu @ Ej.T).astype(np.float32)
    print(f"encoded US={Eu.shape} JP={Ej.shape}")

    active_rows = rows
    cur_S = S
    dropped_shared = []
    anchors = []
    ms = []
    for _round in range(4):
        anchors = strict_anchors(cur_S)
        ms = fill_from_anchors(cur_S, anchors)
        sus = suspect_rows(cur_S, ms, jp_real, story)
        if not sus:
            break
        dropped_shared.extend(active_rows[i]["addr"] for i in sorted(sus))
        keep = [i for i in range(len(active_rows)) if i not in sus]
        active_rows = [active_rows[i] for i in keep]
        cur_S = cur_S[keep]
    print(f"active_rows={len(active_rows)} anchors={len(anchors)} filled={len(ms)} "
          f"dropped_shared={len(dropped_shared)}")

    mods_by_orig = defaultdict(set)
    for e in texts["entries"]:
        mods_by_orig[e["original"]].add(e["module"])

    valid = []
    skips = Counter()
    skip_detail = []
    for a, b in ms:
        t = active_rows[a]["cn"]
        jp = jp_real[b]["original"]
        label = active_rows[a]["label"]
        if not clean_cn(t):
            skips["not_clean"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "not_clean", "label": label})
            continue
        if placeholder_tokens(jp) != placeholder_tokens(t):
            skips["placeholder_mismatch"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "placeholder_mismatch",
                                "label": label, "jp_tokens": placeholder_tokens(jp),
                                "cn_tokens": placeholder_tokens(t)})
            continue
        wrapped = wrap_text(t, word_count=cfg.get("word_count") or 14,
                            wrap_pages=cfg.get("wrap_pages", True),
                            max_lines=cfg.get("max_lines"))
        if placeholder_tokens(wrapped) != placeholder_tokens(t):
            skips["wrap_token_lost"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "wrap_token_lost", "label": label})
            continue
        if mods_by_orig[jp] - {"剧情"}:
            skips["cross_module_collision"] += 1
            skip_detail.append({"a": a, "b": b, "reason": "cross_module_collision",
                                "label": label, "modules": sorted(mods_by_orig[jp])})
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
                {"a": a, "b": b, "label": active_rows[a]["label"], "cn": t}
                for a, b, t in lst]})
            continue
        targets[o] = next(iter(variants))
    print(f"valid_pairs={len(valid)} unique_targets={len(targets)} conflicts={len(conflicts)} "
          f"skips={dict(skips)}")

    pair_records = []
    seen_b = set()
    for o, lst in by_orig.items():
        if o not in targets:
            continue
        a, b, _t = lst[0]
        if b in seen_b:
            continue
        seen_b.add(b)
        pair_records.append({
            "jp_index": b, "jp_addr": jp_real[b]["address"], "original": o,
            "us_index": a, "us_addr": "0x%06X" % active_rows[a]["addr"],
            "translated": targets[o], "sim": round(float(cur_S[a, b]), 4),
            "status": "same" if (cache_by_orig.get(o) or {}).get("translated") == targets[o]
            else "changed",
        })

    lex_files = {}
    for fp in sorted(CACHE.parent.joinpath("lexicon").glob("*.json")):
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
                lex_updates.append({"file": fp.name, "original": o,
                                    "old": data[o], "new": t})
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
    for x in lex_updates:
        print(f"  LEX {x['file']} {x['original'][:30]!r} -> {x['new'][:30]!r}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "us_rows_raw": len(rows), "us_rows_used": len(active_rows),
            "jp_story_real": len(jp_real), "dropped_shared_addrs": [
                "0x%06X" % a for a in dropped_shared],
            "anchors": len(anchors), "filled_pairs": len(ms),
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
            write_json_preserving(CACHE, cache_data)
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
            write_json_preserving(TEXTS, texts)
        print(f"applied: cache={n_cache} lexicon={n_lex} texts={n_texts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
