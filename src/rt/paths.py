"""rt.paths — 全项目唯一的路径来源（参考 ShinyRNG paths.py）。

目录约定：

    PROJECT/
      ├─ configs/<game_id>/    文本/配置/hook/资产
      ├─ roms/origin/          日版原始 ROM
      ├─ roms/outputs/         流水线产物
      ├─ var/                  运行态（config.json、run.log）→ 不进 git
      ├─ work/                 流水线工作目录（已有约定）
      └─ src/rt/               代码（含 web/index.html）

环境变量覆盖（面板拉起子进程时注入或用户显式指定）：
    RT_ROM / RT_OUT / RT_WORK / RT_FONT
"""

from __future__ import annotations

import os
from pathlib import Path

PKG = Path(__file__).resolve().parent
SRC = PKG.parent
PROJECT = SRC.parent

CONFIGS = PROJECT / "configs"
ROMS = PROJECT / "roms"
ORIGIN = ROMS / "origin"
OUTPUTS = ROMS / "outputs"
WORK = PROJECT / "work"
VAR = PROJECT / "var"
WEB = PKG / "web"


def ensure_dirs() -> None:
    """首次运行时建好 var 目录（幂等）。"""
    VAR.mkdir(parents=True, exist_ok=True)


def var(*parts: str, mkdir: bool = True) -> Path:
    p = VAR.joinpath(*parts) if parts else VAR
    if mkdir:
        p.parent.mkdir(parents=True, exist_ok=True)
    return p


def config_file() -> Path:
    return var("config.json")


def run_log() -> Path:
    return var("run.log")


def default_rom() -> Path:
    env = os.environ.get("RT_ROM")
    if env:
        return Path(env)
    # 首选日版红宝石（当前唯一已实现后端）
    hit = ORIGIN / "POKEMON_RUBY_AXVJ00.gba"
    return hit if hit.is_file() else ORIGIN / "POKEMON_RUBY_AXVJ00.gba"


def default_output() -> Path:
    env = os.environ.get("RT_OUT")
    return Path(env) if env else OUTPUTS


def default_work() -> Path:
    env = os.environ.get("RT_WORK")
    return Path(env) if env else WORK


def default_font() -> str:
    return os.environ.get("RT_FONT", "")
