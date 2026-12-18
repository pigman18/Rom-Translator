"""rt.registry — 游戏 × 动作 注册表（参考 ShinyRNG titles/registry.py）。

面板不写死任何游戏/ROM/参数：启动时向这里要 ``snapshot()``，
按游戏列出可执行动作、表单字段、模块元数据与 provider 预设；
点击开始时把「动作 + 表单值」交给 ``build_args`` 翻译成 CLI argv。

新增一代已实现后端：
    1. 在 game_backends/ 实现并登记 backend；
    2. 在 register_builtin() 中 register_game + register_action（如需要）；
    面板自动多出该游戏及可用动作，不需要改前端。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

from .game_backends import list_backends
from .translator import PROVIDER_PRESETS, _DEEPSEEK_MODEL_ALIASES

DEFAULT_ACTION = "full"


@dataclass
class Game:
    id: str
    name: str
    source_lang: str = "ja"
    implemented: bool = False
    note: str = ""


@dataclass
class Action:
    key: str
    name: str
    hint: str = ""
    ready: bool = True
    note: str = ""
    script: str = "rt"
    fields: tuple = ()
    to_args: Optional[Callable[[str, dict], list]] = None


_GAMES: dict[str, Game] = {}
_ACTIONS: dict[str, dict[str, Action]] = {}


def register_game(game_id: str, name: str, *, source_lang: str = "ja",
                  implemented: bool = False, note: str = "") -> None:
    _GAMES.setdefault(game_id, Game(
        id=game_id, name=name, source_lang=source_lang,
        implemented=implemented, note=note))


def register_action(game_id: str, key: str, *, name: str = "",
                    hint: str = "", ready: bool = True, note: str = "",
                    script: str = "rt", fields: tuple = (),
                    to_args: Optional[Callable[[str, dict], list]] = None) -> None:
    _ACTIONS.setdefault(game_id, {})[key] = Action(
        key=key, name=name or key, hint=hint, ready=ready, note=note,
        script=script, fields=tuple(fields), to_args=to_args)


# ── 参数翻译 ─────────────────────────────────────────────────────────────

def _full_args(action: str, params: dict) -> list:
    p = params or {}
    argv = [action or DEFAULT_ACTION]
    rom = str(p.get("rom") or "").strip()
    if rom:
        argv.append(rom)
    out = str(p.get("output") or "").strip()
    if out:
        argv += ["-o", out]
    argv += ["--source", str(p.get("source") or "ja"),
             "--target", str(p.get("target") or "zh-Hans")]
    font = str(p.get("font") or "").strip()
    if font:
        argv += ["--bdf", font]
    mods = p.get("modules") or []
    if isinstance(mods, str):
        mods = [m for m in mods.split(",") if m]
    if mods:
        argv += ["--modules", ",".join(str(m) for m in mods)]
    seed_only = bool(p.get("seed_only"))
    if seed_only:
        argv.append("--seed-only")
    else:
        provider = str(p.get("provider") or "").strip()
        model = str(p.get("model") or "").strip()
        api_key = str(p.get("api_key") or "").strip()
        if provider:
            argv += ["--provider", provider]
        if model:
            model = _DEEPSEEK_MODEL_ALIASES.get(model, model)
            argv += ["--model", model]
        if api_key:
            argv.append(f"--api-key={api_key}")
    batch = str(p.get("batch_size") or "").strip()
    workers = str(p.get("workers") or "").strip()
    if batch:
        argv += ["--batch-size", batch]
    if workers:
        argv += ["--workers", workers]
    return argv


def register_builtin() -> None:
    """登记全部已实现/未实现后端与动作（重复调用幂等）。"""
    for b in list_backends():
        note = "" if b.implemented else "后端尚未实现"
        register_game(b.id, b.name, source_lang=b.source_lang,
                      implemented=b.implemented, note=note)
        register_action(
            b.id, DEFAULT_ACTION,
            name="完整汉化",
            hint="extract → seed/translate → build（含字体/hook/tiles）",
            ready=bool(b.implemented),
            note=note,
            script="rt",
            fields=(
                ("rom", "ROM 文件", ""),
                ("output", "输出目录", "roms/outputs"),
                ("font", "BDF 字体（可选）", ""),
            ),
            to_args=_full_args,
        )


# ── 查询 ────────────────────────────────────────────────────────────────

def games() -> list[Game]:
    register_builtin()
    return list(_GAMES.values())


def default_game() -> str:
    for g in games():
        if g.implemented:
            return g.id
    gs = games()
    return gs[0].id if gs else ""


def game(game_id: str) -> Optional[Game]:
    return _GAMES.get(game_id)


def actions(game_id: str) -> dict[str, Action]:
    return dict(_ACTIONS.get(game_id, {}))


def build_args(action: str, params: dict, game_id: str = "") -> list:
    """把动作 + 参数翻译成 CLI argv（不含 python/-m 前缀）。"""
    act = actions(game_id or default_game()).get(action or DEFAULT_ACTION)
    if act is None:
        raise ValueError("当前游戏不支持动作：%s" % action)
    if not act.ready or act.to_args is None:
        raise ValueError(act.note or "该动作尚未接入")
    return list(act.to_args(act.key, params or {}))


def build_command(action: str, params: dict, game_id: str = "") -> list[str]:
    """完整命令 argv：``<python> -u -m rt <args>``（供启动与复制命令共用）。"""
    import sys
    act = actions(game_id or default_game()).get(action or DEFAULT_ACTION)
    script = act.script if act else "rt"
    return [sys.executable, "-u", "-m", script] + build_args(action, params, game_id)


def modules_snapshot(game_id: str) -> dict:
    import contextlib
    import io

    try:
        # config_loader 在加载模块时会 print 调试行；面板快照不需要污染控制台
        with contextlib.redirect_stdout(io.StringIO()),                 contextlib.redirect_stderr(io.StringIO()):
            from .modules import list_groups, list_module_meta
            meta = list_module_meta(game_id)
            groups = list_groups(game_id)
    except Exception:
        return {"items": [], "groups": []}
    items = [m for m in meta if not groups or m.get("group") in groups]
    return {"items": items, "groups": list(groups)}


def snapshot() -> dict:
    register_builtin()
    gs = games()
    default = default_game()
    mods = {}
    for g in gs:
        if g.implemented:
            mods[g.id] = modules_snapshot(g.id)
    return {
        "games": [
            {"id": g.id, "name": g.name, "implemented": g.implemented,
             "source_lang": g.source_lang, "note": g.note}
            for g in gs
        ],
        "default_game": default,
        "actions": {
            gid: [
                {"id": a.key, "name": a.name, "hint": a.hint,
                 "ready": a.ready, "note": a.note,
                 "fields": [list(f) for f in a.fields]}
                for a in acts.values()
            ]
            for gid, acts in _ACTIONS.items()
        },
        "modules": mods,
        "providers": [
            {"id": pid, "default_model": preset[1]}
            for pid, preset in PROVIDER_PRESETS.items()
        ],
        "default_action": DEFAULT_ACTION,
    }
