#!/usr/bin/env python3
"""批量运行 bot 场景（默认全部正式场景，即 scene_saves.json 里非 _ 开头的场景）。

用法：
    python scripts/scene/run_all_scenes.py                 # 跑全部正式场景
    python scripts/scene/run_all_scenes.py bag dex shop    # 只跑指定场景
    python scripts/scene/run_all_scenes.py --jobs 4        # 并发数（默认 2）
    python scripts/scene/run_all_scenes.py --include-probe # 含 _probe 诊断场景
    python scripts/scene/run_all_scenes.py --skip-done     # 跳过本次 ROM SHA 已跑成功的场景

输出：每个场景调用 bot/run.py（默认存档、默认产物目录），结果汇总落
work/{gameId}/bot_all_runs.json（只读汇总，不改流水线路径）。
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = r"C:\Python314\python.exe"
GAME = "POKEMON_RUBY_AXVJ00"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# 与 scripts/scene/scene_gate.py / scripts/textdata/run_verify_batch.py 口径一致：
# 工具/取证类脚本不是汉化验收场景。
TOOLS = {
    "font_capture", "font_dump", "font_probe", "font_talk",
    "images_dump", "ref_probe", "page_sweep", "shop",
    "fr_menu", "fr_pair", "fr_pair2", "fr_text", "_diag", "_diag2",
}


def profile_for_game(game: str) -> str:
    """流水线默认来源 jp / jp-zh 对应的 profile（US 参考场景不在默认批量内）。"""
    if game == "POKEMON_RUBY_AXVJ00":
        return "ruby_jp"
    if game == "POKEMON_SAPP_AXPJ00":
        return "sapphire_jp"
    return ""


def script_supports_profile(script: Path, profile: str) -> bool:
    """静态检查 pokeRS 场景的 games 声明；无声明或 all 视为支持。"""
    if not profile:
        return True
    text = script.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"games\s*=\s*\{([^}]*)\}", text)
    if not m:
        return True
    keys = set(re.findall(r"([A-Za-z_]\w*)\s*=", m.group(1)))
    return not keys or "all" in keys or profile in keys


def scene_list(include_probe: bool, include_tools: bool = False):
    p = ROOT / "bot" / "scenes" / GAME / "saves" / "scene_saves.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    names = list((m.get("scenes") or {}).keys())
    profile = profile_for_game(GAME)
    out = []
    for n in names:
        if not include_probe and n.startswith("_"):
            continue
        if not include_tools and n in TOOLS:
            continue
        script = ROOT / "bot" / "scenes" / GAME / f"{n}.lua"
        if not script.is_file():
            script = ROOT / "bot" / "scenes" / "pokeRS" / f"{n}.lua"
        if not script.is_file():
            continue
        if not script_supports_profile(script, profile):
            print(f"[all] skip {n}: 脚本不支持 profile {profile}（US 参考场景）", flush=True)
            continue
        out.append(n)
    return out


def run_one(scene: str, translated: Path, timeout: int, sources: str | None = None):
    t0 = time.time()
    cmd = [PY, str(ROOT / "bot" / "run.py"), GAME, scene]
    if sources:
        cmd += ["--sources", sources]
    try:
        p = subprocess.run(
            cmd, cwd=ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout)
        out = (p.stdout or "") + "\n" + (p.stderr or "")
        rc = p.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or "") if isinstance(e.stdout, str) else ""
        rc = -9
    run_dir = None
    m = re.search(r"frame-aligned pairs:\s*(.+?manifest\.json)", out)
    if m:
        run_dir = m.group(1).strip()
        if run_dir.endswith("manifest.json"):
            run_dir = run_dir[: -len("manifest.json")]
    pairs = None
    m2 = re.search(r"(\d+)\s+frame-aligned pairs", out)
    if m2:
        pairs = int(m2.group(1))
    return {
        "scene": scene,
        "rc": rc,
        "seconds": round(time.time() - t0, 1),
        "pairs": pairs,
        "run_dir": run_dir,
        "tail": out.strip().splitlines()[-4:] if out.strip() else [],
        "rom_sha": sha256(translated),
    }


def main() -> int:
    global GAME
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--game", default=GAME, help="游戏目录/产物名（默认 POKEMON_RUBY_AXVJ00）")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--include-probe", action="store_true")
    ap.add_argument("--include-tools", action="store_true")
    ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--sources", default=None, metavar="SOURCE_IDS",
                    help="传给 bot/run.py --sources，如 jp,jp-zh,us-zh,jp-zh-chr5122")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    GAME = args.game

    translated = ROOT / "roms" / "outputs" / f"{GAME}_translated.gba"
    cur_sha = sha256(translated)
    scenes = args.scenes or scene_list(args.include_probe, args.include_tools)

    out_path = Path(args.out) if args.out else ROOT / "work" / GAME / "bot_all_runs.json"
    done = {}
    if args.skip_done and out_path.is_file():
        try:
            old = json.loads(out_path.read_text(encoding="utf-8"))
            if old.get("rom_sha") == cur_sha:
                for r in old.get("results", []):
                    if r.get("rc") == 0 and r.get("run_dir"):
                        done[r["scene"]] = r
        except Exception:
            pass
    todo = [s for s in scenes if s not in done]
    print(f"[all] ROM sha={cur_sha[:16]} scenes={len(scenes)} todo={len(todo)} jobs={args.jobs}", flush=True)

    results = dict(done)
    t_start = time.time()
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(run_one, s, translated, args.timeout, args.sources): s for s in todo}
        for fut in cf.as_completed(futs):
            s = futs[fut]
            try:
                r = fut.result()
            except Exception as e:  # noqa: BLE001
                r = {"scene": s, "rc": -1, "error": str(e), "rom_sha": cur_sha}
            results[s] = r
            tag = "OK" if r.get("rc") == 0 else "FAIL"
            print(f"[all] {tag} {s} rc={r.get('rc')} {r.get('seconds')}s pairs={r.get('pairs')}", flush=True)
            if r.get("rc") != 0:
                for line in (r.get("tail") or []):
                    print(f"      {line}", flush=True)
            ordered = [results[k] for k in scenes if k in results]
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps({
                "gameId": GAME, "rom_sha": cur_sha,
                "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
                "results": ordered,
            }, ensure_ascii=False, indent=2), encoding="utf-8")

    ordered = [results[k] for k in scenes if k in results]
    ok = sum(1 for r in ordered if r.get("rc") == 0)
    print(f"[all] done {ok}/{len(ordered)} ok in {round(time.time()-t_start)}s -> {out_path}", flush=True)
    return 0 if ok == len(ordered) else 1


if __name__ == "__main__":
    raise SystemExit(main())
