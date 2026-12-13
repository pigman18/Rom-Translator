#!/usr/bin/env python3
"""华丽大赛结果页标题条：日版/汉化版/CN 参考拼接对比（只读）。

用法：
    python scripts/image/contest_header_compare.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/_probe_contest_full/<stamp> \
        --cn work/.../CN/translated/<frame>.png \
        -o work/contest_header_compare.png

判定标题帧：BG2 map 0x0600E000 的 row1/col3 = 0x00A0、row2/col3 = 0x00B0。
"""
from __future__ import annotations

import argparse
import glob
import os
import struct
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


def find_header_png(side_dir: str) -> str | None:
    for vp in sorted(glob.glob(os.path.join(side_dir, "*.vram.bin"))):
        v = Path(vp).read_bytes()
        if len(v) < 0xE090:
            continue
        if (struct.unpack_from("<H", v, 0xE046)[0] == 0x00A0
                and struct.unpack_from("<H", v, 0xE086)[0] == 0x00B0):
            return vp.replace(".vram.bin", ".png")
    return None


def header_diff(a: Image.Image, b: Image.Image) -> int:
    d = ImageChops.difference(a.crop((0, 0, 240, 24)), b.crop((0, 0, 240, 24)))
    return sum(1 for px in d.getdata() if px != (0, 0, 0))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--cn", required=True, help="CN 参考结果页 PNG")
    ap.add_argument("-o", "--out", default="work/contest_header_compare.png")
    args = ap.parse_args()

    jp = find_header_png(os.path.join(args.run, "origin"))
    our = find_header_png(os.path.join(args.run, "translated"))
    if not jp or not our:
        print(f"[ERR] header frame not found: jp={jp} our={our}")
        return 2

    imgs = [
        ("日版原版", Image.open(jp).convert("RGB")),
        ("本产物（日版汉化）", Image.open(our).convert("RGB")),
        ("CN 参考", Image.open(args.cn).convert("RGB")),
    ]
    diff = header_diff(imgs[1][1], imgs[2][1])
    print(f"jp={jp}")
    print(f"our={our}")
    print(f"cn={args.cn}")
    print(f"OUR vs CN header diff pixels = {diff}")

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
        small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)
    except Exception:
        font = ImageFont.load_default()
        small = font

    fs, hs = 3, 6
    fw, fh = 240 * fs, 160 * fs
    hw, hh = 240 * hs, 26 * hs
    W = fw * 3
    H = 30 + fh + 16 + 3 * (hh + 26) + 16
    sheet = Image.new("RGB", (W, H), (28, 28, 32))
    dr = ImageDraw.Draw(sheet)

    for i, (name, im) in enumerate(imgs):
        x, y = i * fw, 30
        sheet.paste(im.resize((fw, fh), Image.NEAREST), (x, y))
        dr.text((x + 8, 4), name, fill=(255, 230, 120), font=font)

    y = 30 + fh + 16
    for name, im in imgs:
        x = (W - hw) // 2
        sheet.paste(im.crop((0, 0, 240, 26)).resize((hw, hh), Image.NEAREST), (x, y + 24))
        dr.text((x, y), "标题条 · " + name, fill=(255, 230, 120), font=small)
        y += hh + 26

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"saved {args.out} {sheet.size}")
    return 0 if diff == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
