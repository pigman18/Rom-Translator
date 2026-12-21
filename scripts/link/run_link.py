#!/usr/bin/env python3
"""双实例 GBA link harness（mGBA 0.11 dev，本地 link）。

做法：
- 把 origin/translated ROM 复制到 work/_link_trade/{a,b}.gba，
  只改 **头部 12 字节游戏标题**（LINKORIG / LINKTRANS）并重算 header checksum；
  游戏代码/内容不动，产品 ROM 不动。
- 两份存档对齐 131072B，分别给两个核；从 savlib 取存档身份与位置。
- 生成 work/_link_trade/link_config.lua（每侧 output/proof/pos）。
- 以 **一个 mGBA 进程 + 两个游戏** 启动（0.11 本地 link），--script 用
  bot/scenes/<game>/_link_entry.lua；入口按 ROM 标题选择 side/output。
- 等两侧 scene.log 的 `done f=` 后杀进程，输出两侧截图目录。

用法：
  python scripts/link/run_link.py --scene _probe_link_boot
  python scripts/link/run_link.py --scene _probe_link_trade --timeout 900
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Windows 控制台默认 GBK，场景日志里有「⇒」等字符，直接 print 会 UnicodeEncodeError。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[2]
BOT = ROOT / "bot"
sys.path.insert(0, str(BOT / "tools"))
from savlib import rebuild, parse_position  # noqa: E402

GAME = "POKEMON_RUBY_AXVJ00"
WORK = ROOT / "work" / "_link_trade"
ORIGIN_ROM = ROOT / "roms/origin" / f"{GAME}.gba"
TRANS_ROM = ROOT / "roms/outputs" / f"{GAME}_translated.gba"
ORIGIN_SAV = BOT / "scenes" / GAME / "saves" / "pc_warp.sav"
TRANS_SAV = BOT / "scenes" / GAME / "saves" / "pc_warp.sav"
ENTRY = BOT / "scenes" / GAME / "_link_entry.lua"
FLASH = 131072


def find_mgba() -> Path:
    single = ROOT / "emus" / "mGBA" / "mGBA.exe"
    if single.is_file():
        return single
    cands = sorted((ROOT / "tools/mgba_dev").glob("mGBA-build-*/mGBA.exe"))
    if not cands:
        raise SystemExit("[ERR] mGBA dev build not found")
    return cands[-1]


def patch_title(raw: bytes, title: bytes) -> bytes:
    data = bytearray(raw)
    data[0xA0:0xAC] = title.ljust(12, b" ")[:12]
    ck = 0
    for b in data[0xA0:0xBD]:
        ck = (ck - b) & 0xFF
    ck = (ck - 0x19) & 0xFF
    data[0xBD] = ck
    return bytes(data)


def prepare_save(sav: Path, dst: Path) -> tuple[str, str]:
    raw = sav.read_bytes()
    if len(raw) > FLASH:
        raw = raw[:FLASH]
    elif len(raw) < FLASH:
        raw = raw + bytes(FLASH - len(raw))
    dst.write_bytes(raw)
    logical, _ = rebuild(raw)
    ident = logical[0:8].hex(" ")
    pos = parse_position(logical)
    pos_desc = f"{pos['map_name']}:{pos['x']}:{pos['y']}"
    return ident, pos_desc


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_output(*args: str) -> str:
    proc = subprocess.run(["git", "-C", str(ROOT), *args],
                          capture_output=True, text=True, check=False)
    return proc.stdout.strip() if proc.returncode == 0 else f"git-error: {proc.stderr.strip()}"


def utc_now() -> str:
    return datetime.now().astimezone().isoformat()


def write_manifest(work: Path, data: dict) -> None:
    data["updated_at"] = utc_now()
    (work / "manifest.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    global WORK
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--timeout", type=float, default=600.0)
    ap.add_argument("--origin-rom", default=str(ORIGIN_ROM))
    ap.add_argument("--trans-rom", default=str(TRANS_ROM))
    ap.add_argument("--origin-sav", default=str(ORIGIN_SAV))
    ap.add_argument("--trans-sav", default=str(TRANS_SAV))
    ap.add_argument("--mgba", default=None)
    ap.add_argument("--work-dir", default=str(WORK),
                    help="evidence/run directory; default preserves legacy work/_link_trade")
    args = ap.parse_args()

    WORK = Path(args.work_dir).resolve()
    source_o = Path(args.origin_rom).resolve()
    source_t = Path(args.trans_rom).resolve()
    manifest = {
        "schema": 1,
        "created_at": utc_now(),
        "scene": args.scene,
        "head": git_output("rev-parse", "HEAD"),
        "worktree_status": git_output("status", "--porcelain=v1").splitlines(),
        "source_roms": {
            "origin": {"path": str(source_o), "sha256": file_sha256(source_o)},
            "translated": {"path": str(source_t), "sha256": file_sha256(source_t)},
        },
        "accepted": False,
        "acceptance_note": "Bot completion is not visual acceptance; review required.",
    }

    WORK.mkdir(parents=True, exist_ok=True)
    for side in ("origin", "translated"):
        d = WORK / side
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    a = WORK / "a.gba"
    b = WORK / "b.gba"
    a.write_bytes(patch_title(source_o.read_bytes(), b"LINKORIG"))
    b.write_bytes(patch_title(source_t.read_bytes(), b"LINKTRANS"))
    proof_o, pos_o = prepare_save(Path(args.origin_sav), WORK / "a.sav")
    proof_t, pos_t = prepare_save(Path(args.trans_sav), WORK / "b.sav")
    manifest["work_roms"] = {
        "a.gba": file_sha256(a),
        "b.gba": file_sha256(b),
    }
    manifest["saves"] = {
        "origin": {"proof": proof_o, "position": pos_o,
                   "sha256": file_sha256(WORK / "a.sav")},
        "translated": {"proof": proof_t, "position": pos_t,
                       "sha256": file_sha256(WORK / "b.sav")},
    }
    write_manifest(WORK, manifest)

    cfg = (
        "return {\n"
        f"  origin = {{ output = '{str(WORK / 'origin').replace(chr(92), '/')}', "
        f"proof = '{proof_o}', pos = '{pos_o}' }},\n"
        f"  translated = {{ output = '{str(WORK / 'translated').replace(chr(92), '/')}', "
        f"proof = '{proof_t}', pos = '{pos_t}' }},\n"
        "}\n"
    )
    (WORK / "link_config.lua").write_text(cfg, encoding="utf-8")
    print(f"[link] origin save: {Path(args.origin_sav).name} proof={proof_o} pos={pos_o}")
    print(f"[link] trans  save: {Path(args.trans_sav).name} proof={proof_t} pos={pos_t}")
    print(f"[link] config -> {WORK / 'link_config.lua'}")

    mgba = Path(args.mgba) if args.mgba else find_mgba()
    command = [
        str(mgba), "--script", str(ENTRY),
        "-C", "fpsTarget=600", "-C", "mute=1", "-C", "volume=0", "-C", "audioSync=0",
        str(a), str(b),
    ]
    env = {
        **os.environ,
        "BOT_ROOT": str(BOT),
        "BOT_GAME_ID": GAME,
        "BOT_SCENE": args.scene,
        "BOT_LINK_CONFIG": str(WORK / "link_config.lua"),
        "SDL_AUDIODRIVER": "dummy",
    }
    manifest["mgba"] = str(mgba)
    manifest["command"] = command
    write_manifest(WORK, manifest)
    for k in ("BOT_SIDE", "BOT_OUTPUT", "BOT_SAV_PROOF", "BOT_SAV_POS"):
        env.pop(k, None)
    print(f"[link] {' '.join(command)}")
    proc = subprocess.Popen(command, cwd=str(WORK), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    t0 = time.time()
    done = {"origin": False, "translated": False}
    while time.time() - t0 < args.timeout:
        for side in done:
            log = WORK / side / "scene.log"
            if not done[side] and log.is_file():
                txt = log.read_text(encoding="utf-8", errors="replace")
                if re.search(r"^done f=\d+ idx=", txt, re.M):
                    done[side] = True
        if all(done.values()):
            break
        if proc.poll() is not None:
            print(f"[link] mGBA exited early rc={proc.returncode}")
            break
        time.sleep(0.5)

    time.sleep(1.0)
    try:
        proc.kill()
    except Exception:
        pass
    try:
        proc.wait(timeout=5)
    except Exception:
        pass

    print(f"[link] elapsed {time.time() - t0:.1f}s done={done}")
    manifest["elapsed_seconds"] = round(time.time() - t0, 3)
    manifest["done"] = done
    manifest["mgba_returncode_after_stop"] = proc.returncode
    manifest["source_roms_after"] = {
        "origin_sha256": file_sha256(source_o),
        "translated_sha256": file_sha256(source_t),
    }
    manifest["worktree_status_after"] = git_output("status", "--porcelain=v1").splitlines()
    manifest["sides"] = {}
    for side in ("origin", "translated"):
        out = WORK / side
        shots = sorted(out.glob("*.png"))
        print(f"[link] {side}: {len(shots)} shots in {out}")
        log = out / "scene.log"
        tail = []
        if log.is_file():
            tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
            for line in tail[-4:]:
                print(f"  {side}| {line}")
        png_names = {p.name for p in shots}
        index_rows = []
        index_file = out / "index.csv"
        if index_file.is_file():
            with index_file.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.reader(stream):
                    if len(row) >= 4:
                        index_rows.append({"seq": row[0], "frame": row[1],
                                           "name": row[2], "file": row[3]})
        indexed_pngs = {Path(row.get("file", "")).name for row in index_rows if row.get("file")}
        manifest["sides"][side] = {
            "scene_log_tail": tail,
            "png_count": len(shots),
            "png_files": sorted(png_names),
            "index_rows": len(index_rows),
            "index_png_files": sorted(indexed_pngs),
            "missing_indexed_png": sorted(indexed_pngs - png_names),
        }
    write_manifest(WORK, manifest)
    return 0 if all(done.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
