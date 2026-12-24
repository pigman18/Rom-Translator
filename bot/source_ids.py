#!/usr/bin/env python3
"""项目内 ROM 的归一化 source id（目录名 / 图表格标题统一使用）。

规则：
- 所有 bot 采集目录固定写 work/{gameId}/bot/{scene}/{source_id}/{stamp}/{origin|translated}。
- source_id 只由本映射决定；禁止再用 us/our/release 等临时 variant 子目录。
- 未登记 ROM 回退为按文件名生成的 ASCII slug，并在 manifest 里记录。
"""
from __future__ import annotations

import re
from pathlib import Path

# 2026-12-24 标准 source id：jp / jp-zh / us-zh / jp-zh-chr5122 / jp-zh-rsc / us-en。

# key = ROM 文件名（小写）；value = 归一化 source id
SOURCE_ID_BY_BASENAME = {
    # Ruby / Sapphire 日版原版
    "pokemon_ruby_axvj00.gba": "jp",
    "pokemon_sapp_axpj00.gba": "jp",
    # 本项目构建产物（日版底档）
    "pokemon_ruby_axvj00_translated.gba": "jp-zh",
    "pokemon_sapp_axpj00_translated.gba": "jp-zh",
    # 第三方参考
    "宝可梦红宝石美版汉化.gba": "us-zh",
    "宝可梦 蓝宝石 中文名 日版风格[rsc汉化组].gba": "jp-zh-rsc",
    "红宝石日版汉化0.7.2.gba": "jp-zh-chr5122",
    "蓝宝石日版汉化0.7.2.gba": "jp-zh-chr5122",
    # 英文 US 参考
    "pokemon ruby version(us).gba": "us-en",
    "pokemon ruby version 1.1(us).gba": "us-en",
    "pokemon ruby version 1.2(us).gba": "us-en",
    # 其他已存在参考（FRLG）
    "宝可梦火红日版汉化2.2.gba": "jp-zh-frl22",
    "宝可梦叶绿日版汉化2.2.gba": "jp-zh-lgl22",
}


def source_id_for(path: str | Path) -> str:
    """返回 ROM 对应的归一化 source id。"""
    name = Path(str(path).replace("\\", "/")).name.lower()
    if name in SOURCE_ID_BY_BASENAME:
        return SOURCE_ID_BY_BASENAME[name]
    # 试跑产物 _translated_new.gba 与主产物同源
    if name.endswith("_translated_new.gba") or name.endswith("_translated.gba"):
        return "jp-zh"
    stem = Path(name).stem
    slug = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")
    return slug or "unknown"


def rom_basename(path: str | Path) -> str:
    return Path(str(path).replace("\\", "/")).name


# source id -> 各游戏对应的 ROM 路径（相对仓库根）
_ROM_SPECIAL = {
    "us-zh": {
        # 仓库只有红宝石美版汉化 ROM；Sapphire 无对应 ROM，不做假映射
        "POKEMON_RUBY_AXVJ00": "roms/translated/宝可梦红宝石美版汉化.gba",
    },
    "jp-zh-chr5122": {
        "POKEMON_RUBY_AXVJ00": "roms/translated/红宝石日版汉化0.7.2.gba",
        "POKEMON_SAPP_AXPJ00": "roms/translated/蓝宝石日版汉化0.7.2.gba",
    },
    "jp-zh-rsc": {
        "POKEMON_SAPP_AXPJ00": "roms/translated/宝可梦 蓝宝石 中文名 日版风格[RSC汉化组].gba",
    },
    "us-en": {
        "POKEMON_RUBY_AXVJ00": "roms/origin/Pokemon Ruby Version(US).gba",
    },
}


def rom_for_source_id(source_id: str, game: str, root: Path) -> Path:
    """按归一化 source id 解析对应 ROM 路径；未知抛 ValueError。"""
    sid = source_id.strip()
    if sid == "jp":
        return root / "roms" / "origin" / f"{game}.gba"
    if sid == "jp-zh":
        primary = root / "roms" / "outputs" / f"{game}_translated.gba"
        alt = root / "roms" / "outputs" / f"{game}_translated_new.gba"
        cands = [p for p in (primary, alt) if p.is_file()]
        return max(cands, key=lambda p: p.stat().st_mtime) if cands else primary
    rel = (_ROM_SPECIAL.get(sid) or {}).get(game)
    if rel:
        return root / rel
    raise ValueError(f"未知 source_id 或该 ROM 未登记: {sid} ({game})")
