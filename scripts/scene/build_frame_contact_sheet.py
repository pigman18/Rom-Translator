#!/usr/bin/env python3
"""把一次 bot 采集的全部（或指定范围）帧排成联系表，供逐帧目视检查。

不做缩放（scale 默认 1，只允许整数倍 NEAREST）。

用法：
    python scripts/scene/build_frame_contact_sheet.py \
        --run work/POKEMON_SAPP_AXPJ00/bot/<scene>/<timestamp> \
        --side translated --cols 6 --out work/_contact_<scene>.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--side", default="translated",
                    help="origin/translated（默认）或 manifest 中的 source_id（如 jp-zh-ours）")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=0, help="0 表示最后一帧")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    run = Path(args.run)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    pairs = manifest["pairs"]
    end = args.end or len(pairs)
    sel = [p for p in pairs if args.start <= int(p["number"]) <= end]
    if not sel:
        raise SystemExit("没有可选帧")

    def _frame_rel(p):
        fr = p.get("frames") or {}
        if args.side in fr:
            return fr[args.side]
        key = args.side if args.side in ("origin", "translated") else None
        if key and key in p and isinstance(p[key], str) and p[key].endswith(".png"):
            return p[key]
        return f"{args.side}/{int(p['number']):03d}.png"

    im0 = Image.open(run / _frame_rel(sel[0])).convert("RGB")
    fw, fh = im0.size[0] * args.scale, im0.size[1] * args.scale
    label_h = 14
    cols = args.cols
    rows = (len(sel) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * fw, rows * (fh + label_h)), (16, 16, 16))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 11)
    except Exception:
        font = ImageFont.load_default()

    for idx, p in enumerate(sel):
        num = int(p["number"])
        r, c = divmod(idx, cols)
        x, y = c * fw, r * (fh + label_h)
        draw.text((x + 2, y + 1), f"{num:03d} {p.get('scene_step', '')}"[:42],
                  fill=(230, 230, 120), font=font)
        im = Image.open(run / _frame_rel(p)).convert("RGB")
        if args.scale != 1:
            im = im.resize((im.size[0] * args.scale, im.size[1] * args.scale),
                           Image.NEAREST)
        canvas.paste(im, (x, y + label_h))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print(f"{out} {canvas.width}x{canvas.height} frames={len(sel)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
