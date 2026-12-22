#!/usr/bin/env python3
"""对比 move_use_texts 我方 run 与美版汉化参考 run 的采集文本。

用法:
  python scripts/text/compare_move_runs.py <our_run_dir> <us_run_dir> [--json out.json]

run_dir 为含 origin/ translated/ manifest.json 的目录。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from decode_move_caps import decode_caps, parse_caps, guess_encoding, ROOT  # noqa: E402

MOVE_RE = re.compile(r"m(\d{3})_(\d{2})")


def by_move(log_path, side):
    caps = parse_caps(log_path)
    enc = guess_encoding(log_path, caps)
    dec = decode_caps(caps, enc)
    out = {}
    for f, name, h, t in dec:
        m = MOVE_RE.match(name)
        if not m:
            continue
        out.setdefault(int(m.group(1)), []).append((name, t, h))
    return out, enc


def load_move_names(game_id):
    # game_id: POKEMON_RUBY_AXVJ00 / POKEMON_SAPP_AXPJ00
    names = {}
    lex = ROOT / "configs" / game_id / "translate" / "lexicon" / "招式.json"
    if lex.is_file():
        names = json.loads(lex.read_text(encoding="utf-8"))
    jp = {}
    tex = ROOT / "configs" / game_id / "translate" / "texts.json"
    if tex.is_file():
        d = json.loads(tex.read_text(encoding="utf-8"))
        for x in d.get("entries", []):
            if x.get("module") == "招式名" and x.get("table_index") is not None:
                jp[x["table_index"] + 1] = x.get("original", "")
    return names, jp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("our_run")
    ap.add_argument("us_run")
    ap.add_argument("--game", default="POKEMON_RUBY_AXVJ00")
    ap.add_argument("--json")
    args = ap.parse_args()
    our_dir, us_dir = Path(args.our_run), Path(args.us_run)
    our, our_enc = by_move(our_dir / "translated" / "scene.log", "translated")
    us, us_enc = by_move(us_dir / "translated" / "scene.log", "translated")
    names, jp = load_move_names(args.game)

    report = {"our_encoding": our_enc, "us_encoding": us_enc,
              "count_mismatch": [], "text_diff": [], "missing": []}
    all_ids = sorted(set(our) | set(us))
    for mid in all_ids:
        a = our.get(mid, [])
        b = us.get(mid, [])
        if not a or not b:
            report["missing"].append({"move": mid, "our": len(a), "us": len(b)})
            continue
        if len(a) != len(b):
            report["count_mismatch"].append(
                {"move": mid, "our": len(a), "us": len(b),
                 "our_texts": [x[1] for x in a],
                 "us_texts": [x[1] for x in b]})
            continue
        for i, (x, y) in enumerate(zip(a, b), 1):
            if x[1] != y[1]:
                report["text_diff"].append({
                    "move": mid, "idx": i,
                    "name": names.get(jp.get(mid, ""), jp.get(mid, "")),
                    "our": x[1], "us": y[1],
                    "our_hex": x[2], "us_hex": y[2],
                })
    print(f"our encoding={our_enc} us encoding={us_enc}")
    print(f"moves: our={len(our)} us={len(us)}")
    print(f"missing={len(report['missing'])} count_mismatch={len(report['count_mismatch'])} "
          f"text_diff={len(report['text_diff'])}")
    for x in report["missing"]:
        print("  MISSING", x)
    for x in report["count_mismatch"]:
        print(f"  COUNT m{x['move']:03d} our={x['our']} us={x['us']}")

    # 按招式分组打印文本差异
    grouped = {}
    for d in report["text_diff"]:
        grouped.setdefault(d["move"], []).append(d)
    for mid in sorted(grouped):
        nm = grouped[mid][0]["name"]
        print(f"--- m{mid:03d} {nm}")
        for d in grouped[mid]:
            print(f"  [{d['idx']}] 我: {d['our']!r}")
            print(f"      参: {d['us']!r}")
    if args.json:
        Path(args.json).write_text(
            json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
