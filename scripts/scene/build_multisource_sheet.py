#!/usr/bin/env python3
"""多来源逐帧对照大图（按帧号对齐，按所有来源的帧 hash 联合去重）。

用法：
    python scripts/scene/build_multisource_sheet.py \
        --source origin=work/<game>/bot/<scene>/<run>/origin \
        --source translated=work/<game>/bot/<scene>/<run>/translated \
        --out work/_sheet_<scene>.png

去重规则：一帧的 key = (来源1该帧 key, 来源2该帧 key, ...)。
只有 key 与上一张保留帧完全相同才跳过；任一来源发生变化都会保留该帧。
例：来源1 帧1==帧3、来源2 帧2==帧3 时，三帧 key 各不相同，三帧都保留。

--dedup-layers（默认 text）按图层精确 hash 去重：
  text        只比较活动 TextPrinter 窗口所在 BG 的合成文本层（export_text_layers 同口径）
  obj/oam     OAM 精灵层
  bg0..bg3    指定 BG 层（可多选，如 bg0,bg2）
  text,obj    多图层组合：各层分别算精确 hash，任一选定层变化即保留
  all         整帧 PNG hash（旧行为）
需要 vram/pal/io（text 还需 ram + ROM）五件套；2026-12-25 起新采集所有帧默认全量
五件套。旧 run 的 burst 帧没有五件套、文本层为空（无活动文本窗口）或缺少依赖时，
该帧自动回退为整帧 PNG hash，不会误合并。
布局：列=来源（表头为 manifest 归一化 source_id），行=保留帧。
严禁绕过本脚本自写挑帧/拼图逻辑。
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io as _io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
for _p in (ROOT / "scripts" / "tilemap", ROOT / "scripts" / "scene"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import render_layers as RL  # noqa: E402
import export_text_layers as ETL  # noqa: E402
from bot.source_ids import source_id_for, rom_for_source_id  # noqa: E402

LAYER_ALIASES = {"obj": "obj", "oam": "obj", "text": "text",
                 "bg0": "bg0", "bg1": "bg1", "bg2": "bg2", "bg3": "bg3",
                 "all": "all"}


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


def _parse_dedup_layers(spec: str) -> list[str]:
    names = []
    for raw in spec.split(","):
        x = raw.strip().lower()
        if not x:
            continue
        if x not in LAYER_ALIASES:
            raise SystemExit(f"--dedup-layers 未知层: {raw!r}（可选 text,obj/oam,bg0..bg3,all）")
        x = LAYER_ALIASES[x]
        if x not in names:
            names.append(x)
    if not names:
        raise SystemExit("--dedup-layers 不能为空")
    if "all" in names and len(names) > 1:
        raise SystemExit("--dedup-layers all 不能和其它层混用")
    return names


def _manifest_rom_path(name: str, d: Path, manifest: dict | None) -> Path | None:
    """从 manifest.roms 或 source_id 映射找到该来源 ROM 路径。"""
    roms = (manifest or {}).get("roms") or {}
    for key in (name, d.name):
        e = roms.get(key)
        if isinstance(e, dict) and e.get("path"):
            return Path(e["path"])
    for e in roms.values():
        if isinstance(e, dict) and (e.get("dir") == d.name or e.get("source_id") == name):
            if e.get("path"):
                return Path(e["path"])
    game = (manifest or {}).get("gameId") or ""
    if not game:
        for part in d.resolve().parts:
            if part.startswith("POKEMON_"):
                game = part
                break
    if game:
        try:
            return rom_for_source_id(name, game, ROOT)
        except Exception:
            return None
    return None


class _LayerHasher:
    """按选定图层计算每帧精确 key；缺五件套/文本层为空时回退整帧 PNG hash。"""

    def __init__(self, layers: list[str], manifest: dict | None):
        self.layers = layers
        self.manifest = manifest or {}
        self.rom_cache: dict[str, bytes] = {}
        self.stats = {"layer": 0, "missing_dump": 0, "no_text": 0,
                      "missing_ram": 0, "missing_rom": 0, "missing_oam": 0}

    def _rom(self, name: str, d: Path) -> bytes | None:
        p = _manifest_rom_path(name, d, self.manifest)
        if p is None or not p.is_file():
            return None
        key = str(p)
        if key not in self.rom_cache:
            self.rom_cache[key] = p.read_bytes()
        return self.rom_cache[key]

    def key(self, name: str, d: Path, n: int) -> str | None:
        """返回选定层精确 key；缺依赖/文本层为空时返回 None（调用方回退整帧比较）。"""
        if self.layers == ["all"]:
            return None
        frame = f"{n:03d}"
        need = ["vram", "pal", "io"]
        if "obj" in self.layers:
            need.append("oam")
        for k in need:
            if not (d / f"{frame}.{k}.bin").is_file():
                self.stats["missing_dump" if k != "oam" else "missing_oam"] += 1
                return None
        vram = (d / f"{frame}.vram.bin").read_bytes()
        pal = (d / f"{frame}.pal.bin").read_bytes()
        io = (d / f"{frame}.io.bin").read_bytes()
        oam = (d / f"{frame}.oam.bin").read_bytes() if (d / f"{frame}.oam.bin").is_file() else b""
        if len(vram) < RL.VRAM_SIZE or len(pal) < RL.PAL_BG_SIZE or len(io) < 0x10:
            self.stats["missing_dump"] += 1
            return None

        parts: dict[str, str] = {}
        if "text" in self.layers:
            ram_p = d / f"{frame}.ram.bin"
            if not ram_p.is_file():
                self.stats["missing_ram"] += 1
                return None
            rom = self._rom(name, d)
            if rom is None:
                self.stats["missing_rom"] += 1
                return None
            bgs = sorted(ETL.scan_text_bgs(ram_p.read_bytes(), io, rom))
            if not bgs:
                self.stats["no_text"] += 1
                return None
            with contextlib.redirect_stdout(_io.StringIO()):
                arr = RL.compose_layers([f"bg{b}" for b in bgs], vram, pal, io,
                                        oam, (0, 0, 0), True)
            parts["text"] = hashlib.sha256(arr.tobytes()).hexdigest()
        for l in self.layers:
            if l == "text":
                continue
            with contextlib.redirect_stdout(_io.StringIO()):
                if l == "obj":
                    if not oam:
                        self.stats["missing_oam"] += 1
                        return None
                    arr = RL.render_oam(vram, pal, io, oam, (0, 0, 0), True)
                else:
                    arr = RL.render_layer(vram, pal, io, int(l[-1]), False,
                                          (0, 0, 0), True)
            parts[l] = hashlib.sha256(arr.tobytes()).hexdigest()
        self.stats["layer"] += 1
        joined = "|".join(f"{l}:{parts[l]}" for l in self.layers if l in parts)
        return hashlib.sha256(joined.encode()).hexdigest()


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
    ap.add_argument("--dedup-layers", default="text",
                    help="按层去重（默认 text；可选 text,obj/oam,bg0..bg3,all，逗号组合）")
    args = ap.parse_args()
    dedup_layers = _parse_dedup_layers(args.dedup_layers)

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
    manifest_data: dict = {}
    if mp.is_file():
        manifest_data = json.loads(mp.read_text(encoding="utf-8"))
        for pr in manifest_data.get("pairs", []):
            steps[int(pr["number"])] = pr.get("scene_step", "")

    hasher = _LayerHasher(dedup_layers, manifest_data)
    full_hashes: dict[tuple[int, str], str] = {}
    layer_keys: dict[tuple[int, str], str | None] = {}
    for (name, d), (_name2, fr) in zip(sources, frames):
        for n in common:
            full_hashes[(n, name)] = _hash(fr[n])
            layer_keys[(n, name)] = hasher.key(name, d, n)

    # 连续帧比较：两侧（全部来源）都有层 key 时按层 key 比较；
    # 任一侧回退整帧（缺 dump / 文本层为空）时按整帧 hash 比较。
    # 这样不会因为相邻帧在「层 key / 整帧 hash」两种表示间切换而误多保留。
    kept: list[int] = []
    prev_full = None
    prev_layer = None
    for n in common:
        full_key = tuple(full_hashes[(n, name)] for name, _ in frames)
        lk = [layer_keys[(n, name)] for name, _ in frames]
        layer_key = tuple(lk) if all(x is not None for x in lk) else None
        if layer_key is not None and prev_layer is not None:
            same = (layer_key == prev_layer)
        else:
            same = (full_key == prev_full)
        if not same:
            kept.append(n)
            prev_full = full_key
            prev_layer = layer_key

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
    print(f"去重图层: {','.join(dedup_layers)}  "
          f"layer={hasher.stats['layer']} 回退整帧="
          f"{sum(v for k, v in hasher.stats.items() if k != 'layer')} "
          f"({ {k: v for k, v in hasher.stats.items() if k != 'layer' and v} })")
    print(f"共同帧: {len(common)}  保留帧: {len(kept)} -> {kept}")
    print(f"输出: {outp} ({sheet.width}x{sheet.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
