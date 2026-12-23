#!/usr/bin/env python3
"""Build a 2x NEAREST key-state sheet for the shop bot scene.

Usage:
    python scripts/scene/build_shop_sheet.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/shop/<run> \
        --out images/POKEMON_RUBY_AXVJ00/shop_20261223.png

Rows (top -> bottom): key states listed in KEYS; columns: origin / translated.
Frame lookup uses manifest scene_step labels.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

KEYS = (
    ("shop_buylist", "购买列表"),
    ("shop_buy_qty", "购买数量"),
    ("shop_buy_confirm", "购买确认"),
    ("shop_buy_no_sel", "确认框选否"),
    ("shop_buy_cancelled", "取消后左上角金额"),
    ("shop_buy_qty2", "再次进入购买数量"),
    ("shop_buy_confirm2", "再次确认购买"),
    ("shop_buy_done", "扣款后钱包"),
    ("shop_buy_back", "返回列表"),
    ("shop_menu_back", "商店主菜单"),
    ("shop_farewell", "告别语"),
    ("shop_closed", "退出商店"),
)
SCALE = 2
GAP = 8


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="run directory containing manifest.json, origin/ and translated/")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    run = Path(args.run)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    by_step = {p["scene_step"]: p for p in manifest["pairs"]}
    rows = []
    for step, label in KEYS:
        pair = by_step.get(step)
        if not pair:
            raise SystemExit(f"missing scene_step: {step}")
        rows.append(pair)

    w, h = 240 * SCALE, 160 * SCALE
    sheet = Image.new(
        "RGB",
        (w * 2 + GAP, h * len(rows) + GAP * (len(rows) - 1)),
        (0, 0, 0),
    )
    for row, pair in enumerate(rows):
        y = row * (h + GAP)
        for col, side in enumerate(("origin", "translated")):
            im = Image.open(run / pair[side]).convert("RGB")
            im = im.resize((w, h), Image.NEAREST)
            sheet.paste(im, (col * (w + GAP), y))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"saved {out} {sheet.size} rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
