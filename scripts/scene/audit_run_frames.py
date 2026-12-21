#!/usr/bin/env python3
"""逐帧批量核对一次 bot 采集（只读取证，不写 ROM、不改 run）。

对 manifest.json 的每一对 origin/translated 帧计算：
  - 差异像素数（任一 RGB 通道不同即算 1 像素）与包围盒；
  - 任一侧是否整帧全黑；
并核对 translated ROM SHA256 与期望值（--expect-sha）。

用法：
    python scripts/scene/audit_run_frames.py \
        work/POKEMON_SAPP_AXPJ00/bot/<scene>/<timestamp> \
        --expect-sha <translated_sha256> [--json-out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def frame_stats(origin_path: Path, translated_path: Path) -> dict:
    o = np.asarray(Image.open(origin_path).convert("RGB"))
    t = np.asarray(Image.open(translated_path).convert("RGB"))
    if o.shape != t.shape:
        return {"size_mismatch": True, "origin_shape": list(o.shape),
                "translated_shape": list(t.shape)}
    diff = np.any(o != t, axis=2)
    n = int(diff.sum())
    box = None
    if n:
        ys, xs = np.nonzero(diff)
        box = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return {
        "diff_px": n,
        "bbox": box,
        "origin_black": bool(not o.any()),
        "translated_black": bool(not t.any()),
    }


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("run", help="run 目录（含 manifest.json / origin / translated）")
    ap.add_argument("--expect-sha", default="", help="期望的 translated ROM SHA256")
    ap.add_argument("--json-out", default="", help="逐帧统计 JSON 输出（可选）")
    args = ap.parse_args()

    run = Path(args.run)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    pairs = manifest.get("pairs") or []
    roms = manifest.get("roms") or {}
    t_sha = str(((roms.get("translated") or {}).get("sha256") or "")).lower()
    o_sha = str(((roms.get("origin") or {}).get("sha256") or "")).lower()
    sha_ok = (not args.expect_sha) or (t_sha == args.expect_sha.lower())

    print(f"[audit] game={manifest.get('gameId')} scene={manifest.get('scene')} "
          f"run={run.name} frames={len(pairs)} status={manifest.get('status')}")
    print(f"[audit] origin_sha={o_sha}")
    print(f"[audit] translated_sha={t_sha} expect_ok={sha_ok}")

    rows = []
    zero_diff = []
    black_frames = []
    size_bad = []
    max_px = 0
    for pair in pairs:
        num = int(pair["number"])
        step = pair.get("scene_step", "")
        o_path = run / pair["origin"]
        t_path = run / pair["translated"]
        st = frame_stats(o_path, t_path)
        st.update(number=num, scene_step=step)
        rows.append(st)
        if st.get("size_mismatch"):
            size_bad.append(num)
            continue
        if st["diff_px"] == 0:
            zero_diff.append(num)
        if st["diff_px"] > max_px:
            max_px = st["diff_px"]
        if st["origin_black"] or st["translated_black"]:
            black_frames.append({"number": num, "step": step,
                                 "origin_black": st["origin_black"],
                                 "translated_black": st["translated_black"]})

    print(f"[audit] zero_diff={len(zero_diff)} changed={len(rows)-len(zero_diff)-len(size_bad)} "
          f"max_diff={max_px} black_frames={len(black_frames)} size_bad={len(size_bad)}")
    if zero_diff:
        print(f"[audit] zero_diff_numbers={zero_diff[:40]}")
    if black_frames:
        print(f"[audit] black_frames={black_frames[:40]}")
    if size_bad:
        print(f"[audit] size_bad={size_bad[:40]}")

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "run": str(run),
            "scene": manifest.get("scene"),
            "origin_sha": o_sha,
            "translated_sha": t_sha,
            "expect_ok": sha_ok,
            "frames": rows,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[audit] json -> {out}")

    return 0 if (sha_ok and not black_frames and not size_bad) else 1


if __name__ == "__main__":
    raise SystemExit(main())
