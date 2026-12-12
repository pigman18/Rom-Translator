#!/usr/bin/env python3
"""PC 盒子静态标签验收：patched run 与 CN 参考 run 的四块区域逐像素对比。

用法：
  python scripts/verify/pc_storage_labels.py <patched_run> --ref <cn_run>

区域（240x160 原生坐标）：
  title  (0,0,80,16)      ポケモンデータ → 宝可梦概况
  party  (80,0,64,16)     てもちポケモン → 队伍宝可梦（move 模式）
  close  (176,0,64,16)    ボックスをとじる → 关闭盒子
  back   (136,136,32,16)  もどる → 返回
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageChops

REGIONS = {
    "title": (0, 0, 80, 16),
    "party": (80, 0, 64, 16),
    "close": (176, 0, 64, 16),
    "back": (136, 136, 32, 16),
}
# 每个区域在哪些帧检查
FRAMES = {
    84: ["title", "close", "back"],
    172: ["title", "party", "close"],
}


def crop(img: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    x, y, w, h = box
    return img.crop((x, y, x + w, y + h))


def diff_px(a: Image.Image, b: Image.Image) -> int:
    d = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    return sum(1 for p in d.getdata() if p != (0, 0, 0))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", help="patched run 目录（含 translated/）")
    ap.add_argument("--ref", required=True, help="CN 参考 run 目录")
    ap.add_argument("--out", default=None, help="对照图输出目录")
    args = ap.parse_args()

    run = Path(args.run)
    ref = Path(args.ref)
    out = Path(args.out) if args.out else run / "_label_check"
    out.mkdir(parents=True, exist_ok=True)

    total_fail = 0
    for frame, names in FRAMES.items():
        p = run / "translated" / f"{frame:03d}.png"
        r = ref / "translated" / f"{frame:03d}.png"
        if not p.is_file() or not r.is_file():
            print(f"[SKIP] frame {frame}: 缺 {p if not p.is_file() else r}")
            continue
        pi, ri = Image.open(p), Image.open(r)
        for name in names:
            box = REGIONS[name]
            pa, ra = crop(pi, box), crop(ri, box)
            d = diff_px(pa, ra)
            scale = 6
            cmp = Image.new("RGB", (pa.width * scale * 2 + 8, pa.height * scale), (24, 24, 24))
            cmp.paste(pa.resize((pa.width * scale, pa.height * scale), Image.NEAREST), (0, 0))
            cmp.paste(ra.resize((ra.width * scale, ra.height * scale), Image.NEAREST),
                      (pa.width * scale + 8, 0))
            cmp_path = out / f"{frame:03d}_{name}.png"
            cmp.save(cmp_path)
            status = "PASS" if d == 0 else "FAIL"
            if d:
                total_fail += 1
            print(f"frame {frame:03d} {name:5s} diff={d:4d}px {status}  {cmp_path}")
    print(f"\n{'ALL PASS' if total_fail == 0 else f'FAIL {total_fail}'}")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
