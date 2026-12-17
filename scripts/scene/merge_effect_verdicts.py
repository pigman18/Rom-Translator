#!/usr/bin/env python3
"""合并多个审图子代理的 verdict_*.json，产出 build_effect_sheets.py apply 用的 bug_marks.json。

用法：
  python scripts/scene/merge_effect_verdicts.py \
      --dir work/<game>/effect_review \
      --out work/<game>/effect_review/bug_marks.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--glob", default="verdict_*.json")
    args = ap.parse_args()

    d = Path(args.dir)
    bugs = []
    n = 0
    seen = set()
    files = sorted(d.glob(args.glob))
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"[skip] {f.name}: {e}")
            continue
        for v in data.get("verdicts", []):
            n += 1
            if str(v.get("verdict", "")).upper() != "BUG":
                continue
            key = (v["scene"], int(v["seq"]))
            if key in seen:
                continue
            seen.add(key)
            note = v.get("note", "")
            conf = v.get("confidence", "")
            bugs.append({"scene": v["scene"], "seq": int(v["seq"]),
                         "name": v.get("name", ""),
                         "note": f"{note}（置信度:{conf}）" if conf else note,
                         "confidence": conf})
    out = {"files": [f.name for f in files], "total_verdicts": n,
           "bugs": bugs}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2),
                              encoding="utf-8")
    print(f"files={len(files)} verdicts={n} bugs={len(bugs)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
