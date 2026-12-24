#!/usr/bin/env python3
"""多来源逐帧对照大图（按帧号对齐，按所有来源的帧 hash 联合去重）。

用法：
    python scripts/scene/build_multisource_sheet.py \
        --source origin=work/<game>/bot/<scene>/<run>/origin \
        --source translated=work/<game>/bot/<scene>/<run>/translated \
        --out work/_sheet_<scene>.png

去重规则：一帧的 key = (来源1该帧hash, 来源2该帧hash, ...)。
只有 key 与上一张保留帧完全相同才跳过；任一来源发生变化都会保留该帧。
例：来源1 帧1==帧3、来源2 帧2==帧3 时，三帧 key 各不相同，三帧都保留。
布局：列=来源（表头为 manifest 归一化 source_id），行=保留帧。
严禁绕过本脚本自写挑帧/拼图逻辑。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bot.source_ids import source_id_for  # noqa: E402


def _font(size: int):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _load_source(spec: str) -> tuple[str, Path]:
    if "=" not in spec:
        raise SystemExit(f"--source 需要 NAME=DIR，收到: {spec}")
    name, dirname = spec.split("=", 1)
    p = Path(dirname).expanduser().resolve()
    if not p.is_dir():
        raise SystemExit(f"来源目录不存在: {p}")
    return name.strip(), p


def _rom_label(d: Path, fallback: str) -> str:
    """表头显示归一化 source_id：优先 manifest.roms[side].source_id，旧 manifest 回退映射。"""
    mp = d.parent / "manifest.json"
    side = d.name.lower()
    if mp.is_file():
        try:
            roms = json.loads(mp.read_text(encoding="utf-8")).get("roms") or {}
            entry = roms.get(side) or roms.get(d.name)
            if entry:
                if entry.get("source_id"):
                    return str(entry["source_id"])
                if entry.get("path"):
                    return source_id_for(entry["path"])
        except Exception:
            pass
    return fallback


def _frames(d: Path) -> dict[int, Path]:
    out: dict[int, Path] = {}
    for f in d.iterdir():
        if f.is_file() and f.suffix.lower() == ".png" and re.fullmatch(r"\d+", f.stem):
            out[int(f.stem)] = f
    return out


def _hash(path: Path) -> str:
    with Image.open(path) as im:
        return hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", action="append", required=True,
                    help="NAME=DIR，可重复；列顺序按传入顺序")
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", default=None,
                    help="可选：manifest.json 路径；缺省自动查第一来源父目录")
    ap.add_argument("--frames", default=None,
                    help="可选：只保留这些共同帧号（逗号分隔，如 10,11,36,49）；缺省保留全部")
    ap.add_argument("--crop", default=None,
                    help="可选：裁剪框 x0,y0,x1,y1（在拼接单元上裁剪，不缩放）；缺省整帧")
    args = ap.parse_args()

    crop_box = None
    if args.crop:
        parts = [int(x) for x in args.crop.split(",")]
        if len(parts) != 4:
            raise SystemExit("--crop 需要 x0,y0,x1,y1 四个整数")
        crop_box = tuple(parts)

    frame_filter = None
    if args.frames:
        frame_filter = {int(x) for x in args.frames.split(",") if x.strip()}

    sources = [_load_source(x) for x in args.source]
    labels = [_rom_label(d, name) for name, d in sources]
    frames = [(name, _frames(d)) for name, d in sources]
    common = sorted(set.intersection(*(set(fr) for _, fr in frames)))
    if frame_filter is not None:
        common = [n for n in common if n in frame_filter]
    if not common:
        raise SystemExit("各来源没有共同帧号")

    steps: dict[int, str] = {}
    mp = Path(args.manifest) if args.manifest else (
        Path(args.source[0].split("=", 1)[1]).resolve().parent / "manifest.json")
    if mp.is_file():
        m = json.loads(mp.read_text(encoding="utf-8"))
        for pr in m.get("pairs", []):
            steps[int(pr["number"])] = pr.get("scene_step", "")

    hashes: dict[tuple[int, str], str] = {}
    for name, fr in frames:
        for n in common:
            hashes[(n, name)] = _hash(fr[n])

    kept: list[int] = []
    prev_key = None
    for n in common:
        key = tuple(hashes[(n, name)] for name, _ in frames)
        if key != prev_key:
            kept.append(n)
            prev_key = key

    imgs = {(n, name): (Image.open(fr[n]).convert("RGB").crop(crop_box)
                        if crop_box else Image.open(fr[n]).convert("RGB"))
            for name, fr in frames for n in kept}
    max_w = max(im.width for im in imgs.values())
    max_h = max(im.height for im in imgs.values())
    gap = 4
    head_h = 18
    cell_w = max_w
    cell_h = max_h
    f_head = _font(15)
    for sz in (15, 13, 12, 11, 10, 9):
        f_head = _font(sz)
        if max(f_head.getlength(t) for t in labels) <= cell_w:
            break
    ncol = len(frames)
    nrow = len(kept)
    # 所有间距统一为 gap：四周边距、列间距、行间距、表头与首行间距
    W = 2 * gap + ncol * cell_w + (ncol - 1) * gap
    H = 2 * gap + head_h + gap + nrow * cell_h + (nrow - 1) * gap + gap

    sheet = Image.new("RGB", (W, H), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for ci, label in enumerate(labels):
        x = gap + ci * (cell_w + gap)
        tw = f_head.getlength(label)
        draw.text((x + (cell_w - tw) / 2, gap), label, font=f_head,
                  fill=(255, 255, 255))
    y = gap + head_h + gap
    for n in kept:
        for ci, (name, _) in enumerate(frames):
            x = gap + ci * (cell_w + gap)
            sheet.paste(imgs[(n, name)], (x, y))
        y += cell_h + gap

    outp = Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(outp)
    print(f"来源: {labels}")
    print(f"共同帧: {len(common)}  保留帧: {len(kept)} -> {kept}")
    print(f"输出: {outp} ({sheet.width}x{sheet.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
