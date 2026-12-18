"""rt.detect — 从 ROM 文件本身识别游戏（复用 game_backends 注册表）。

面板顶部的 ROM 文件是唯一真相来源：按 ROM 头 0xAC 的 4 字节游戏码认后端，
不靠手选；认不出返回 ok=False，由面板提示。
"""

from __future__ import annotations

from pathlib import Path

from .game_backends import UnsupportedGameError, get_backend
from .game_backends.registry import detect_game, read_game_code


def detect(path) -> dict | None:
    if not path:
        return None
    p = Path(str(path))
    if not p.is_file():
        return None
    try:
        code = read_game_code(p)
    except OSError:
        return None
    try:
        game_id = detect_game(p, reject_us=True)
    except UnsupportedGameError as e:
        return {"ok": False, "game": "", "name": "", "code": code,
                "implemented": False, "note": str(e)}
    if game_id == "unknown":
        return {"ok": False, "game": "", "name": "", "code": code,
                "implemented": False, "note": f"未知 ROM 码: {code}"}
    backend = get_backend(game_id)
    note = "" if backend.implemented else "已识别，但后端尚未实现"
    return {
        "ok": True,
        "game": game_id,
        "name": backend.name,
        "code": code,
        "source_lang": backend.source_lang,
        "implemented": backend.implemented,
        "note": note,
    }
