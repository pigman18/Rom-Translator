#!/usr/bin/env python3
"""把去重后的翻译效果帧做成联系表：审图用（origin|translated 对照）与最终交付图。

子命令：
  review  --index effect_index.json --out work/.../effect_review
          每页 4 对 origin|translated（原尺寸 1x，不缩放），带帧名/序号标签；
          同时写 review_pages.json 记录每页包含哪些 (scene, seq, name)。
  apply   --index effect_index.json --bugs bug_marks.json --images-dir images/<game>
          按 BUG 标记剔除问题帧；剩余帧每场景拼一张 2x NEAREST 说明图
          -> images/<game>/effect_<scene>_<date>.png
          BUG 帧原图拷到 work/<game>/effect_review/bug_shots/ 并写 bug_report.md。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]


def get_font(size: int):
    for p in FONT_CANDIDATES:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def tag_strip(w: int, h: int, text: str, font):
    strip = Image.new("RGB", (w, h), (24, 24, 24))
    d = ImageDraw.Draw(strip)
    d.text((3, 1), text, fill=(255, 255, 255), font=font)
    return strip


def cmd_review(args):
    idx = json.loads(Path(args.index).read_text(encoding="utf-8"))
    out = Path(args.out)
    sheets = out / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    font = get_font(13)
    pages = []
    page_no = 0

    for sc in idx["scenes"]:
        shots = sc["shots"]
        scene = sc["scene"]
        for start in range(0, len(shots), 4):
            grp = shots[start:start + 4]
            page_no += 1
            title_h = 22
            tag_h = 16
            pair_w = 240 * 2
            pair_h = 160 + tag_h
            cols = 2
            rows = (len(grp) + cols - 1) // cols
            W = pair_w * cols + 6 * (cols + 1)
            H = title_h + rows * (pair_h + 6) + 6
            canvas = Image.new("RGB", (W, H), (12, 12, 12))
            d = ImageDraw.Draw(canvas)
            d.text((6, 3), f"P{page_no:03d}  scene={scene}  frames={len(grp)}  "
                           f"(origin | translated)", fill=(255, 230, 120), font=font)
            entries = []
            for k, sh in enumerate(grp):
                r, c = divmod(k, cols)
                x = 6 + c * (pair_w + 6)
                y = title_h + r * (pair_h + 6)
                o = Image.open(sh["origin"]).convert("RGB")
                t = Image.open(sh["translated"]).convert("RGB")
                canvas.paste(o, (x, y + tag_h))
                canvas.paste(t, (x + 240, y + tag_h))
                label = f"{sh['seq']:03d} {sh['name']} [{sh['seq']:03d}]"
                canvas.paste(tag_strip(pair_w, tag_h,
                                       f"{label}   O|T", font), (x, y))
                entries.append({"scene": scene, "seq": sh["seq"],
                                "name": sh["name"], "translated": sh["translated"],
                                "origin": sh["origin"]})
            fn = sheets / f"P{page_no:03d}_{scene}.png"
            canvas.save(fn)
            pages.append({"page": page_no, "sheet": str(fn),
                          "scene": scene, "frames": entries})

    (out / "review_pages.json").write_text(json.dumps({
        "gameId": idx.get("gameId"), "rom_sha": idx.get("rom_sha"),
        "pages": pages,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"review pages={page_no} -> {sheets}")
    return 0


def cmd_apply(args):
    idx = json.loads(Path(args.index).read_text(encoding="utf-8"))
    bugs = {"bugs": []}
    if args.bugs and Path(args.bugs).is_file():
        bugs = json.loads(Path(args.bugs).read_text(encoding="utf-8"))
    bug_keys = {}
    for b in bugs.get("bugs", []):
        key = (b["scene"], int(b["seq"]))
        bug_keys.setdefault(key, []).append(b.get("note", ""))

    images_dir = Path(args.images_dir)
    images_dir.mkdir(parents=True, exist_ok=True)
    review_dir = Path(args.review_dir) if args.review_dir else (
        ROOT / "work" / idx.get("gameId", "game") / "effect_review")
    bug_dir = review_dir / "bug_shots"
    if bug_dir.is_dir():
        shutil.rmtree(bug_dir)
    bug_dir.mkdir(parents=True, exist_ok=True)

    exclude = set()
    if args.exclude_status and Path(args.exclude_status).is_file():
        st = json.loads(Path(args.exclude_status).read_text(encoding="utf-8"))
        exclude = {k for k, v in st.items() if v.get("warp_suspect")}
    date = args.date or datetime.now().strftime("%Y%m%d")
    font_title = get_font(20)
    font_tag = get_font(14)
    made = []
    bug_frames = []
    stats = {"scenes_in": 0, "scenes_out": 0, "frames_in": 0,
             "frames_bug": 0, "frames_out": 0}
    for sc in idx["scenes"]:
        stats["scenes_in"] += 1
        scene = sc["scene"]
        if scene in exclude:
            # 未到达目标地图（warp 未生效）的场景：画面是误操作写入的通用界面，
            # 不属于该场景的翻译效果，不进 images。
            stats.setdefault("scenes_excluded_warp", []).append(scene)
            continue
        good = []
        for sh in sc["shots"]:
            stats["frames_in"] += 1
            key = (scene, int(sh["seq"]))
            if key in bug_keys:
                stats["frames_bug"] += 1
                dst = bug_dir / f"{scene}_{sh['seq']:03d}_{sh['name']}.png"
                shutil.copyfile(sh["translated"], dst)
                od = bug_dir / f"{scene}_{sh['seq']:03d}_{sh['name']}_origin.png"
                shutil.copyfile(sh["origin"], od)
                bug_frames.append({
                    "scene": scene, "seq": sh["seq"], "name": sh["name"],
                    "note": " / ".join(bug_keys[key]),
                    "translated": str(dst), "origin": str(od),
                    "source_run": sc.get("run_dir"),
                })
                continue
            good.append(sh)
        if not good:
            continue
        stats["scenes_out"] += 1
        stats["frames_out"] += len(good)
        cell_w, cell_h = 480, 320          # 2x NEAREST
        tag_h = 26
        cols = min(4, len(good))
        rows = (len(good) + cols - 1) // cols
        pad = 8
        title_h = 36
        W = cols * cell_w + pad * (cols + 1)
        H = title_h + rows * (cell_h + tag_h + pad) + pad
        canvas = Image.new("RGB", (W, H), (16, 16, 16))
        d = ImageDraw.Draw(canvas)
        d.text((pad, 6), f"{scene} — 翻译效果（去重后 {len(good)} 帧，2x，{date}）",
               fill=(255, 255, 255), font=font_title)
        for k, sh in enumerate(good):
            r, c = divmod(k, cols)
            x = pad + c * (cell_w + pad)
            y = title_h + r * (cell_h + tag_h + pad)
            d.text((x + 2, y + 4), f"{sh['seq']:03d} {sh['name']}",
                   fill=(255, 230, 120), font=font_tag)
            im = Image.open(sh["translated"]).convert("RGB")
            if im.size != (240, 160):
                im = im.resize((240, 160), Image.NEAREST)
            im2 = im.resize((cell_w, cell_h), Image.NEAREST)
            canvas.paste(im2, (x, y + tag_h))
        fn = images_dir / f"effect_{scene}_{date}.png"
        canvas.save(fn)
        made.append({"scene": scene, "frames": len(good), "image": str(fn)})

    (review_dir / "bug_frames.json").write_text(json.dumps({
        "gameId": idx.get("gameId"), "rom_sha": idx.get("rom_sha"),
        "generated": date, "bugs": bug_frames,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# 翻译效果图巡检 BUG 标记（{idx.get('gameId')}，ROM {str(idx.get('rom_sha'))[:16]}，{date}）",
             "", f"- 问题帧数: {len(bug_frames)}（原图在 `bug_shots/`，均未进入 images）", ""]
    for b in bug_frames:
        lines.append(f"- `{b['scene']}` seq={b['seq']:03d} `{b['name']}`：{b['note']}")
    (review_dir / "bug_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))
    print(f"images -> {images_dir}  ({len(made)} sheets); bug shots -> {bug_dir}")
    return 0


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("review")
    r.add_argument("--index", required=True)
    r.add_argument("--out", required=True)
    r.set_defaults(func=cmd_review)
    a = sub.add_parser("apply")
    a.add_argument("--index", required=True)
    a.add_argument("--bugs", default=None)
    a.add_argument("--images-dir", required=True)
    a.add_argument("--review-dir", default=None)
    a.add_argument("--date", default=None)
    a.add_argument("--exclude-status", default=None,
                   help="scene_status.json；warp_suspect=true 的场景不生成效果图")
    a.set_defaults(func=cmd_apply)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
