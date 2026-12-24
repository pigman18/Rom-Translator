#!/usr/bin/env python3
"""按帧导出“纯文本图层”供初次验收（基于 scripts/tilemap/render_layers.py）。

流程：扫描该帧 ram.bin 里的真实 TextPrinter 窗口 → 取模板 bgNum → 用
render_layers.py 的 render_layer/compose_layers 只合成这些 BG 文本层，
屏蔽背景框/图标。没有活动文本窗口的帧输出黑图（不跳过，保持帧号对齐）。

用法：
    python scripts/scene/export_text_layers.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/title_menu/<stamp> \
        --game POKEMON_RUBY_AXVJ00 \
        --out work/POKEMON_RUBY_AXVJ00/text_layers/title_menu/<stamp>
"""
from __future__ import annotations

import argparse
import contextlib
import io as _io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "tilemap"))
sys.path.insert(0, str(ROOT))
import render_layers as RL  # noqa: E402
from bot.source_ids import rom_for_source_id  # noqa: E402


def u16(b, o):
    return int.from_bytes(b[o:o + 2], "little")


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def scan_text_bgs(ram: bytes, io: bytes, rom: bytes) -> set[int]:
    """扫 JP/AXVJ TextPrinter 窗口，返回真实文本窗口使用的 BG 层集合。"""
    dispcnt = u16(io, 0)
    layers = {}
    for b in range(4):
        if not (dispcnt & (1 << (8 + b))):
            continue
        cnt = u16(io, 0x08 + 2 * b)
        layers[b] = (((cnt >> 2) & 3), ((cnt >> 8) & 0x1F),
                     bool((cnt >> 7) & 1))
    if not layers or len(ram) < 0x20:
        return set()
    n = len(ram) // 4
    arr = np.frombuffer(ram[:n * 4], dtype=np.uint8).reshape(n, 4)
    words = (arr[:, 0].astype(np.uint32) | (arr[:, 1].astype(np.uint32) << 8)
             | (arr[:, 2].astype(np.uint32) << 16)
             | (arr[:, 3].astype(np.uint32) << 24))
    cand = np.nonzero((words >= 0x08000000) & (words < 0x0A000000))[0]
    found: set[int] = set()
    for i in cand:
        o = int(i) * 4
        if o + 0x20 > len(ram):
            continue
        tpl = int(words[i]) & ~1
        txt = u32(ram, o + 0x10)
        tm = ram[o + 0x0A]
        fn = ram[o + 0x0B]
        st = u16(ram, o + 0x04)
        idx = u16(ram, o + 0x14)
        tb = u16(ram, o + 0x16)
        okp = ((0x08000000 <= txt < 0x0A000000)
               or (0x02000000 <= txt < 0x02040000)
               or (0x03000000 <= txt < 0x03008000))
        if not (okp and tm <= 7 and fn <= 7 and st < 0x10
                and idx < 0x400 and tb < 0x400):
            continue
        off = tpl - 0x08000000
        if off < 0 or off + 0x14 > len(rom):
            continue
        page = rom[off:off + 0x14]
        cb = page[1]
        td = u32(page, 0x0C)
        tmm = u32(page, 0x10)
        for b, (lcb, lsb, bpp8) in layers.items():
            want_td = 0x06000000 + lcb * (0x8000 if bpp8 else 0x4000)
            want_tm = 0x06000000 + lsb * 0x800
            if cb == lcb and td == want_td and tmm == want_tm:
                found.add(page[0])
                break
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sources", default=None,
                    help="逗号分隔 source_id；缺省取 manifest.source_ids 或 jp-orig,jp-zh-ours")
    ap.add_argument("--scale", type=int, default=1)
    args = ap.parse_args()
    run = args.run.resolve()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    sids = ([x.strip() for x in args.sources.split(",") if x.strip()]
            if args.sources else (manifest.get("source_ids")
                                  or ["jp-orig", "jp-zh-ours"]))
    args.out.mkdir(parents=True, exist_ok=True)
    stats = {}
    for sid in sids:
        side_dir = run / sid
        if not side_dir.is_dir():
            continue
        rom = rom_for_source_id(sid, args.game, ROOT).read_bytes()
        out_dir = args.out / sid
        out_dir.mkdir(parents=True, exist_ok=True)
        frames = sorted(int(p.name.split(".")[0]) for p in side_dir.glob("*.vram.bin"))
        n_text = 0
        for n in frames:
            name = f"{n:03d}"
            _, vram, pal, io, oam, _ = RL.load_dumps(side_dir, name)
            ram_path = side_dir / f"{name}.ram.bin"
            ram = ram_path.read_bytes() if ram_path.is_file() else b""
            bgs = sorted(scan_text_bgs(ram, io, rom)) if ram else []
            if bgs:
                n_text += 1
                with contextlib.redirect_stdout(_io.StringIO()):
                    arr = RL.compose_layers([f"bg{b}" for b in bgs], vram, pal, io,
                                            oam, (0, 0, 0), False)
            else:
                arr = np.zeros((RL.SCREEN_H, RL.SCREEN_W, 3), dtype=np.uint8)
            img = Image.fromarray(arr if arr.shape[-1] == 3 else arr[..., :3])
            if args.scale != 1:
                img = img.resize((img.width * args.scale, img.height * args.scale),
                                 Image.NEAREST)
            img.save(out_dir / f"{name}.png")
        stats[sid] = (len(frames), n_text)
    print(f"text layers -> {args.out}  {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
