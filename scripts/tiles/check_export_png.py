#!/usr/bin/env python3
"""检查导出的 tiles PNG 是否像「黑图/空图/几乎单色」的坏图。

背景：手工导出资产时曾因 sprite_size / palette / raw_size 参数错，导出成
全黑或只剩边框的空图，导入后界面显示异常。本脚本在导入前对 PNG 做快速
体检，不写 ROM、不改资产。

用法：
    # 检查单个文件
    python scripts/tiles/check_export_png.py configs/POKEMON_RUBY_AXVJ00/tiles/0x083A2618_00.png
    # 检查目录下所有 PNG
    python scripts/tiles/check_export_png.py configs/POKEMON_RUBY_AXVJ00/tiles
    # 严格模式：非背景像素低于 5% 也算可疑
    python scripts/tiles/check_export_png.py <path> --min-ink 0.05

判据（任一命中即标记 SUSPECT）：
  - 唯一颜色数 <= 1（全透明/全单色，典型「导出成黑图」）
  - 单一颜色占比 > 98%
  - 非背景像素占比 < --min-ink（默认 0.005）
背景像素 = 最常见的颜色（通常透明色被渲染成黑/固定色）。
退出码：0 全部通过；1 有可疑项。
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from PIL import Image


def check(path: Path, min_ink: float) -> tuple[bool, str]:
    try:
        im = Image.open(path)
    except Exception as e:  # noqa: BLE001
        return False, f"无法打开: {e}"
    im = im.convert("RGB")
    w, h = im.size
    pixels = list(im.getdata())
    total = len(pixels)
    counter = Counter(pixels)
    ncolors = len(counter)
    top_color, top_n = counter.most_common(1)[0]
    top_ratio = top_n / total
    ink_ratio = 1.0 - top_ratio

    reasons = []
    if ncolors <= 1:
        reasons.append(f"颜色数={ncolors}（空白/单色）")
    if top_ratio > 0.98:
        reasons.append(f"单色占比={top_ratio:.0%}")
    if ink_ratio < min_ink:
        reasons.append(f"非背景像素={ink_ratio:.1%} < {min_ink:.1%}")

    ok = not reasons
    detail = (
        f"{w}x{h} 颜色数={ncolors} 主色={top_color} 占比={top_ratio:.0%} "
        f"非背景={ink_ratio:.1%}"
    )
    if reasons:
        detail += "  ← SUSPECT: " + ", ".join(reasons)
    return ok, detail


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="PNG 文件或包含 PNG 的目录")
    ap.add_argument("--min-ink", type=float, default=0.01,
                    help="非背景像素占比下限，默认 0.01")
    a = ap.parse_args()

    p = Path(a.path)
    if p.is_dir():
        files = sorted(p.glob("*.png"))
    elif p.is_file():
        files = [p]
    else:
        print(f"[ERR] 路径不存在: {p}")
        return 2
    if not files:
        print(f"[ERR] 没有 PNG: {p}")
        return 2

    bad = 0
    for f in files:
        ok, detail = check(f, a.min_ink)
        flag = "OK  " if ok else "SUSP"
        print(f"[{flag}] {f.name}: {detail}")
        if not ok:
            bad += 1

    print(f"\n合计 {len(files)} 张，可疑 {bad} 张")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
