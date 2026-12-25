#!/usr/bin/env python3
"""按 bot 采集 run 生成 images/{gameId}/{scene}.png 场景说明图。

规则（2026-12-24 用户明确，优先级最高）：
- 来源仅为 jp / jp-zh（原版日版 vs 日版汉化）两列，不再混入 us 等参考源；
- 统一调用 scripts/scene/build_multisource_sheet.py 按帧号对齐、全来源帧 hash 联合去重；
- 直接保存为 images/{gameId}/{sceneId}.png，每次生成覆盖同名文件（不建子目录、不带日期后缀）。

用法：
    python scripts/scene/build_all_scene_images.py \
        --runs-json work/POKEMON_RUBY_AXVJ00/bot_all_runs.json \
        --game POKEMON_RUBY_AXVJ00 [--scenes shop exp_share_use]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable

# 固定两列：jp（原版日版） + jp-zh（日版汉化）
IMAGE_SOURCES = ("jp", "jp-zh")


def build_one(scene: str, run_dir: Path, out_root: Path,
              dedup_layers: str = "text") -> dict:
    out = out_root / f"{scene}.png"
    res = {"scene": scene, "run_dir": str(run_dir), "out": None, "errors": []}
    missing = [sid for sid in IMAGE_SOURCES if not (run_dir / sid).is_dir()]
    if missing:
        res["errors"].append(f"缺少来源目录: {missing}")
        return res
    cmd = [
        PY, str(ROOT / "scripts/scene/build_multisource_sheet.py"),
        "--source", f"jp={run_dir / IMAGE_SOURCES[0]}",
        "--source", f"jp-zh={run_dir / IMAGE_SOURCES[1]}",
        "--manifest", str(run_dir / "manifest.json"),
        "--dedup-layers", dedup_layers,
        "--out", str(out),
    ]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode == 0 and out.is_file():
        res["out"] = str(out)
    else:
        res["errors"].append(((p.stdout or "") + "\n" + (p.stderr or "")).strip()[-500:])
    return res


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-json", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--dedup-layers", default="text",
                    help="传给 build_multisource_sheet.py 的按层去重（默认 text）")
    ap.add_argument("--scenes", nargs="*", default=None)
    args = ap.parse_args()

    runs = json.loads(Path(args.runs_json).read_text(encoding="utf-8"))
    out_root = ROOT / "images" / args.game
    out_root.mkdir(parents=True, exist_ok=True)
    want = set(args.scenes or [])
    items = []
    for r in runs.get("results", []):
        if r.get("rc") != 0 or not r.get("run_dir"):
            continue
        sc = r["scene"]
        if want and sc not in want:
            continue
        items.append((sc, Path(r["run_dir"])))

    results = []
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(build_one, sc, rd, out_root, args.dedup_layers): sc
                for sc, rd in items}
        for fut in cf.as_completed(futs):
            r = fut.result()
            results.append(r)
            tag = "OK" if r["out"] else "FAIL"
            print(f"[image] {tag} {r['scene']} -> {r['out'] or ('; '.join(r['errors']))[:200]}",
                  flush=True)
    meta = ROOT / "work" / args.game / "scene_images.json"
    meta.parent.mkdir(parents=True, exist_ok=True)
    meta.write_text(json.dumps(sorted(results, key=lambda x: x["scene"]),
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[image] done {len(results)} -> {out_root}")
    return 0 if all(r["out"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
