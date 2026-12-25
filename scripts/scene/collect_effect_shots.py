#!/usr/bin/env python3
"""从 bot 全场景采集中提取「翻译效果」候选帧并做去重索引（只读，不改 run 目录）。

输入：
  - 批量运行结果 JSON（scripts/scene/run_all_scenes.py 产出）
  - 各 run 的 translated/index.csv（第 4 节字段：seq,frame,name,png,dispcnt,bg0..bg3,stable,settled）
  - 对应 PNG（translated/ 与 origin/）

规则：
  1. 只取 shot 关键帧：按名称识别（多帧序列以 _NN 结尾；2026-12-25 起 burst 也全量 dump，不能再靠 png-only 区分）。
  2. 跳过 settled==0（超时强拍的过渡帧）。
  3. translated 与 origin 像素完全一致 ⇒ 无翻译变化（纯地图/图形），不算效果图。
  4. 全局 md5 完全去重；同场景内近重复（差异 < 0.4% 像素且差异框很小）合并为一簇，
     保留簇内第一帧（截图序号最小）。

输出：--out 指定的 JSON：{gameId, rom_sha, scenes: [{scene, run_dir, shots:[...] }], stats}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def load_csv(p: Path):
    rows = []
    if not p.is_file():
        return rows
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split(",")
        if len(parts) < 11 or not parts[0].isdigit():
            continue
        rows.append({
            "seq": int(parts[0]), "frame": int(parts[1]), "name": parts[2],
            "png": parts[3], "dispcnt": parts[4],
            "stable": int(parts[9]), "settled": int(parts[10]),
        })
    return rows


def load_shot_seqs(log_path: Path):
    """从 scene.log 解析 shot 帧序号：2026-12-25 起 burst/capture_until 也全量 dump，
    多帧序列按名称 `_NN` 后缀识别，排除它们后剩下的是单帧 shot 关键帧。"""
    import re
    out = set()
    if not log_path.is_file():
        return out
    pat = re.compile(r"\[SHOT (\d+)\] name=(\S+)")
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = pat.search(line)
        if m and not re.search(r"_\d{2}$", m.group(2)):
            out.add(int(m.group(1)))
    return out


def burst_reps(rows, shot_seqs):
    """burst 帧按名称前缀（去掉 _NN 后缀）分组，每组取最后一个序号作候选代表帧。"""
    import re
    pat = re.compile(r"^(.+)_(\d{2})$")
    groups = {}
    for row in rows:
        seq = row["seq"]
        if seq in shot_seqs:
            continue
        m = pat.match(row["name"])
        if not m:
            continue
        groups.setdefault(m.group(1), []).append(row)
    reps = []
    for g, rs in groups.items():
        rs.sort(key=lambda r: r["seq"])
        reps.append(rs[-1])
    reps.sort(key=lambda r: r["seq"])
    return reps


def load_rgb(p: Path) -> np.ndarray:
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


def diff_stats(a: np.ndarray, b: np.ndarray):
    d = np.any(a != b, axis=2)
    n = int(d.sum())
    if n == 0:
        return 0, None
    ys, xs = np.where(d)
    return n, [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


NEAR_ABS_PIX = 350        # 同场景近重复：不同像素数 <= 350（占 240x160 画面 0.9%，视觉上几乎同图）
NEAR_PIX = 0.004          # （保留旧字段兼容）
NEAR_BBOX_AREA = 0.12     # （保留旧字段兼容）


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default="POKEMON_RUBY_AXVJ00")
    ap.add_argument("--runs", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-near", action="store_true", help="不做同场景近重复合并")
    args = ap.parse_args()

    game = args.game
    runs_p = Path(args.runs) if args.runs else ROOT / "work" / game / "bot_all_runs.json"
    out_p = Path(args.out) if args.out else ROOT / "work" / game / "effect_index.json"
    data = json.loads(runs_p.read_text(encoding="utf-8"))
    rom_sha = data.get("rom_sha")

    scenes_out = []
    seen_md5 = {}
    stats = {"shots": 0, "skip_unstable": 0, "skip_same_as_origin": 0,
             "skip_dup_global": 0, "skip_near_dup": 0, "kept": 0, "failed_scenes": []}

    for r in data.get("results", []):
        scene = r.get("scene")
        if r.get("rc") != 0 or not r.get("run_dir"):
            stats["failed_scenes"].append(scene)
            continue
        run_dir = Path(r["run_dir"])
        if run_dir.name == "manifest.json":
            run_dir = run_dir.parent
        mf = run_dir / "manifest.json"
        if not mf.is_file():
            stats["failed_scenes"].append(scene)
            continue
        try:
            man = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            stats["failed_scenes"].append(scene)
            continue
        msha = ((man.get("roms") or {}).get("translated") or {}).get("sha256")
        if rom_sha and msha and msha != rom_sha:
            continue
        rows = load_csv(run_dir / "translated" / "index.csv")
        shot_seqs = load_shot_seqs(run_dir / "translated" / "scene.log")
        # 候选帧：shot 关键帧（带 dumps）优先，再补 burst 组末帧（部分生成场景只在 burst 里留画面）
        cand = [r for r in rows
                if ((run_dir / "translated" / f"{r['seq']:03d}.vram.bin").is_file()
                    or r["seq"] in shot_seqs)]
        n_shot = len(cand)
        cand += burst_reps(rows, shot_seqs)
        shots = []
        kept_arrays = []     # (seq, arr) 用于近重复比较
        for ci, row in enumerate(cand):
            seq = row["seq"]
            kind = "shot" if ci < n_shot else "burst"
            stats["shots"] += 1
            if kind == "shot" and row["settled"] == 0:
                stats["skip_unstable"] += 1
                continue
            tp = run_dir / "translated" / f"{seq:03d}.png"
            op = run_dir / "origin" / f"{seq:03d}.png"
            if not tp.is_file() or not op.is_file():
                continue
            t = load_rgb(tp)
            o = load_rgb(op)
            nd, bbox = diff_stats(t, o)
            if nd == 0:
                stats["skip_same_as_origin"] += 1
                continue
            md5 = hashlib.md5(tp.read_bytes()).hexdigest()
            if md5 in seen_md5:
                stats["skip_dup_global"] += 1
                continue
            # 同场景近重复：整帧不同像素数 <= NEAR_ABS_PIX
            # （菜单光标移动、雨滴/动画相位等造成的极少量像素差）
            dup_of = None
            if not args.no_near:
                for kseq, karr in kept_arrays:
                    kd, _kbb = diff_stats(t, karr)
                    if kd <= NEAR_ABS_PIX:
                        dup_of = kseq
                        break
            if dup_of is not None:
                stats["skip_near_dup"] += 1
                continue
            seen_md5[md5] = {"scene": scene, "seq": seq, "name": row["name"]}
            kept_arrays.append((seq, t))
            stats["kept"] += 1
            shots.append({
                "seq": seq, "frame": row["frame"], "name": row["name"],
                "kind": kind,
                "stable": row["stable"], "settled": row["settled"],
                "translated": str(tp), "origin": str(op),
                "diff_vs_origin": nd, "diff_bbox": bbox,
                "md5": md5,
            })
        if shots:
            scenes_out.append({"scene": scene, "run_dir": str(run_dir),
                               "timestamp": run_dir.name, "shots": shots})

    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps({
        "gameId": game, "rom_sha": rom_sha, "stats": stats,
        "scenes": scenes_out,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"scenes_with_shots={len(scenes_out)} kept={stats['kept']} "
          f"shots={stats['shots']} same_as_origin={stats['skip_same_as_origin']} "
          f"near_dup={stats['skip_near_dup']} global_dup={stats['skip_dup_global']} "
          f"unstable={stats['skip_unstable']} failed_scenes={len(stats['failed_scenes'])}")
    print(f"-> {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
