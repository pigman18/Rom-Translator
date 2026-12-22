#!/usr/bin/env python3
"""合并后的 pokeRS 关键状态说明图（origin / translated 双列，2x NEAREST）。

覆盖：all_save_sweep、overworld_sweep、ui_sweep、newgame_sweep。
默认取 work/<game>/bot/<scene>/merge/ 下最新 manifest。

用法：
    python scripts/scene/build_pokeRS_merged_sheet.py --game POKEMON_RUBY_AXVJ00
    python scripts/scene/build_pokeRS_merged_sheet.py --game POKEMON_SAPP_AXPJ00
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SCENES = {
    "all_save_sweep": [
        ("search_dex_open", "图鉴打开"),
        ("search_search_top", "图鉴搜索顶"),
        ("list_dex_5char", "五字名波士可多拉"),
        ("te_list_00", "训练家之眼列表0"),
        ("te_detail_08", "训练家之眼详情8"),
        ("all_save_closed", "结束"),
    ],
    "overworld_sweep": [
        ("bag_use_p1", "背包使用说明1"),
        ("bp_bag_pockets_00_start", "背包口袋扫描"),
        ("party_action_menu", "队伍动作菜单"),
        ("sti_battle_types", "摘要对战技能图标"),
        ("csr_battle_detail", "技能详情往返"),
        ("pk_summary_info", "宝可病毒摘要"),
        ("ao_msg_final", "已在场提示"),
    ],
    "ui_sweep": [
        ("ui_save_confirm", "存档确认"),
        ("ui_opt_open", "设置"),
        ("ui_dexlist", "图鉴列表"),
        ("ui_area_map", "图鉴分布图"),
        ("ui_navtr_detail", "训练家之眼详情"),
        ("ui_card", "训练家卡正面"),
        ("ui_card_back", "训练家卡背面"),
    ],
    "newgame_sweep": [
        ("ng_typed", "命名键盘键入"),
        ("ng_after_keyboard", "确认名字"),
        ("ng_truck", "搬家卡车"),
        ("ng_save_prompt", "保存询问"),
        ("ng_save_done", "保存完成"),
    ],
}
SCALE = 2


def font(size):
    for cand in (r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build(game: str, variant: str) -> None:
    out_dir = ROOT / "images" / game
    out_dir.mkdir(parents=True, exist_ok=True)
    f = font(14)
    for scene, queries in SCENES.items():
        runs = sorted((ROOT / "work" / game / "bot" / scene / variant).glob("*/manifest.json"))
        if not runs:
            print(f"[skip] 缺少采集: {scene}")
            continue
        run = runs[-1].parent
        manifest = json.loads(runs[-1].read_text(encoding="utf-8"))
        by_step = {p["scene_step"]: p for p in manifest["pairs"]}
        rows = []
        for step, label in queries:
            pair = by_step.get(step)
            if not pair:
                print(f"[warn] {scene} 缺帧 {step}")
                continue
            rows.append((label, pair))
        if not rows:
            continue
        w, h = 240 * SCALE, 160 * SCALE
        gap = 8
        label_h = 22
        canvas = Image.new("RGB", (w * 2 + gap, len(rows) * (h + label_h)), (20, 20, 20))
        draw = ImageDraw.Draw(canvas)
        for i, (label, pair) in enumerate(rows):
            y = i * (h + label_h)
            draw.text((4, y + 3), f"{label}  #{pair['number']}  origin | translated",
                      fill=(255, 230, 100), font=f)
            for col, side in enumerate(("origin", "translated")):
                im = Image.open(run / pair[side]).convert("RGB")
                im = im.resize((w, h), Image.NEAREST)
                canvas.paste(im, (col * (w + gap), y + label_h))
        out = out_dir / f"{scene}_20261222.png"
        canvas.save(out)
        print(f"saved {out} {canvas.size} rows={len(rows)} run={run.name}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--variant", default="merge")
    args = ap.parse_args()
    build(args.game, args.variant)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
