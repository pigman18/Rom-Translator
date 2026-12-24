#!/usr/bin/env python3
"""按 run 批量生成验收资产：完整大图 + 纯文本图层图（都调用统一脚本）。

用法：
    python scripts/scene/build_all_scene_images.py \
        --runs-json work/POKEMON_RUBY_AXVJ00/bot_all_runs_2src.json \
        --game POKEMON_RUBY_AXVJ00 --sources jp-orig,jp-zh-ours --jobs 4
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


def run_cmd(cmd: list[str]) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, ((p.stdout or "") + "\n" + (p.stderr or "")).strip()


def build_one(scene: str, run_dir: Path, game: str, sids: list[str],
              out_root: Path, skip_existing: bool) -> dict:
    od = out_root / scene
    full = od / "full.png"
    text_png = od / "text.png"
    text_layers = od / "text_layers"
    res = {"scene": scene, "run_dir": str(run_dir), "full": None,
           "text": None, "text_layers": None, "errors": []}
    src_args = []
    for sid in sids:
        src_args += ["--source", f"{sid}={run_dir / sid}"]
    if not (skip_existing and full.is_file()):
        rc, out = run_cmd([PY, str(ROOT / "scripts/scene/build_multisource_sheet.py"),
                           *src_args, "--out", str(full)])
        if rc == 0:
            res["full"] = str(full)
        else:
            res["errors"].append(f"full: {out[-500:]}")
    else:
        res["full"] = str(full)
    has_dumps = all(any((run_dir / sid).glob("*.vram.bin")) for sid in sids)
    if has_dumps:
        if not (skip_existing and text_png.is_file()):
            rc, out = run_cmd([PY, str(ROOT / "scripts/scene/export_text_layers.py"),
                               "--run", str(run_dir), "--game", game,
                               "--out", str(text_layers),
                               "--sources", ",".join(sids)])
            if rc != 0:
                res["errors"].append(f"text_layers: {out[-500:]}")
        res["text_layers"] = str(text_layers)
        tsrc = []
        for sid in sids:
            tsrc += ["--source", f"{sid}={text_layers / sid}"]
        if all((text_layers / sid).is_dir() and any((text_layers / sid).glob("*.png"))
               for sid in sids):
            if not (skip_existing and text_png.is_file()):
                rc, out = run_cmd([PY, str(ROOT / "scripts/scene/build_multisource_sheet.py"),
                                   *tsrc, "--out", str(text_png)])
                if rc == 0:
                    res["text"] = str(text_png)
                else:
                    res["errors"].append(f"text_sheet: {out[-500:]}")
            else:
                res["text"] = str(text_png)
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
    ap.add_argument("--sources", default="jp-orig,jp-zh-ours")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out-root", default=None)
    ap.add_argument("--scenes", nargs="*", default=None)
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()
    sids = [x.strip() for x in args.sources.split(",") if x.strip()]
    runs = json.loads(Path(args.runs_json).read_text(encoding="utf-8"))
    items = []
    want = set(args.scenes or [])
    for r in runs.get("results", []):
        if r.get("rc") != 0 or not r.get("run_dir"):
            continue
        sc = r["scene"]
        if want and sc not in want:
            continue
        items.append((sc, Path(r["run_dir"])))
    out_root = Path(args.out_root) if args.out_root else (
        ROOT / "work" / args.game / "verify_assets")
    out_root.mkdir(parents=True, exist_ok=True)
    results = []
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(build_one, sc, rd, args.game, sids, out_root,
                          args.skip_existing): sc for sc, rd in items}
        for fut in cf.as_completed(futs):
            r = fut.result()
            results.append(r)
            tag = "OK" if r["full"] and not r["errors"] else "PART"
            print(f"[assets] {tag} {r['scene']} full={bool(r['full'])} "
                  f"text={bool(r['text'])} {('; '.join(r['errors']))[:200]}",
                  flush=True)
    (out_root / "_assets.json").write_text(
        json.dumps(sorted(results, key=lambda x: x["scene"]),
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[assets] done {len(results)} -> {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
