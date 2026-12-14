#!/usr/bin/env python3
"""把 link run 的 origin/translated 同帧拼成高清 PNG。

用法：
    python scripts/link/make_link_sheets.py work/_link_trade
    python scripts/link/make_link_sheets.py work/_link_trade --frames l7_choose,l7_menu,l7_x10
    python scripts/link/make_link_sheets.py work/_link_trade --contact
    python scripts/link/make_link_sheets.py work/_link_trade --scale 6 --out work/_link_trade/sheets

输出：
    <out>/pair_<frame>.png   左 origin | 右 translated，最近邻放大（默认 4x）
    <out>/contact.png        --contact 时输出：全部帧 1x 双联网格（4 列）
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 240, 160
DEFAULT_SCALE = 4
GAP = 8
LABEL_H = 18


def find_frames(run: Path, requested: str | None) -> list[str]:
    ro = run / "origin"
    rt = run / "translated"
    if not ro.is_dir() or not rt.is_dir():
        raise SystemExit(f"[ERR] 缺少 origin/ 或 translated/: {run}")
    if requested:
        names = [s.strip() for s in requested.split(",") if s.strip()]
    else:
        names = sorted(p.stem for p in ro.glob("*.png"))
    keep = []
    for name in names:
        if (ro / f"{name}.png").is_file() and (rt / f"{name}.png").is_file():
            keep.append(name)
        else:
            print(f"[skip] {name}: 两侧不同时存在")
    return keep


def open_pair(run: Path, name: str) -> tuple[Image.Image, Image.Image]:
    o = Image.open(run / "origin" / f"{name}.png").convert("RGB")
    t = Image.open(run / "translated" / f"{name}.png").convert("RGB")
    if o.size != (W, H):
        o = o.resize((W, H), Image.NEAREST)
    if t.size != (W, H):
        t = t.resize((W, H), Image.NEAREST)
    return o, t


def make_pair(o: Image.Image, t: Image.Image, name: str, scale: int) -> Image.Image:
    canvas = Image.new("RGB", (W * 2 * scale + GAP, H * scale + LABEL_H), (18, 18, 18))
    canvas.paste(o.resize((W * scale, H * scale), Image.NEAREST), (0, LABEL_H))
    canvas.paste(t.resize((W * scale, H * scale), Image.NEAREST), (W * scale + GAP, LABEL_H))
    d = ImageDraw.Draw(canvas)
    d.text((4, 4), f"origin  {name}", fill=(230, 230, 230))
    d.text((W * scale + GAP + 4, 4), f"translated  {name}", fill=(230, 230, 230))
    return canvas


def make_contact(run: Path, names: list[str], cols: int = 4) -> Image.Image:
    cell_w, cell_h = W * 2 + GAP, H + LABEL_H
    rows = (len(names) + cols - 1) // cols
    canvas = Image.new("RGB", (cell_w * cols, cell_h * rows), (18, 18, 18))
    for i, name in enumerate(names):
        o, t = open_pair(run, name)
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        canvas.paste(o, (x, y + LABEL_H))
        canvas.paste(t, (x + W + GAP, y + LABEL_H))
        ImageDraw.Draw(canvas).text((x + 2, y + 3), name, fill=(220, 220, 220))
    return canvas


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run", type=Path, help="含 origin/ 与 translated/ 的 run 目录")
    ap.add_argument("--frames", default=None, help="逗号分隔帧名；默认全部")
    ap.add_argument("--scale", type=int, default=DEFAULT_SCALE, help="单帧放大倍数")
    ap.add_argument("--contact", action="store_true", help="额外输出联系表")
    ap.add_argument("--out", type=Path, default=None, help="输出目录")
    a = ap.parse_args()

    run = a.run.resolve()
    names = find_frames(run, a.frames)
    if not names:
        print("[ERR] 没有可拼的帧")
        return 2
    out = (a.out or (run / "sheets")).resolve()
    out.mkdir(parents=True, exist_ok=True)

    for name in names:
        o, t = open_pair(run, name)
        sheet = make_pair(o, t, name, max(1, a.scale))
        dst = out / f"pair_{name}.png"
        sheet.save(dst)
        print(f"[pair] {dst}")

    if a.contact:
        contact = make_contact(run, names)
        dst = out / "contact.png"
        contact.save(dst)
        print(f"[contact] {dst}  ({len(names)} 帧)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
