#!/usr/bin/env python3
"""Build a 2x NEAREST key-state sheet for the safari_zone bot scene.

Usage:
    python scripts/scene/build_safari_zone_sheet.py \
        --run work/POKEMON_RUBY_AXVJ00/bot/safari_zone/<run> \
        --out images/POKEMON_RUBY_AXVJ00/safari_zone_20261223.png

Rows (top -> bottom): key states listed in KEYS; columns: origin / translated.
Frame lookup uses manifest scene_step labels (no hard-coded frame numbers).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

KEYS = (
    ("sv_counter", "狩猎入口"),
    ("sv_pay_prompt", "付费前"),
    ("sv_pay_2", "确认付费"),
    ("sv_pay_3", "扣款前对话"),
    ("sv_pay_5", "扣 500 后"),
    ("sv_safari_in", "进入狩猎地带"),
    ("sv_grass_in", "草丛"),
    ("sv_action_menu", "动作菜单"),
    ("sv_battle_in", "战斗开场"),
    ("sv_menu_ball", "四格菜单·球"),
    ("sv_menu_pokeblock", "四格菜单·宝可块"),
    ("sv_menu_run", "四格菜单·逃走"),
    ("sv_menu_go_near", "四格菜单·靠近"),
    ("sv_menu_ball_back", "四格菜单·球回选"),
    ("sv_throw_end", "投球结束"),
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
