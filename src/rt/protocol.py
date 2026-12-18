"""rt.protocol — 面板与子进程之间的唯一协议（参考 ShinyRNG protocol.py）。

只有当面板拉起子进程并设置 ``RT_UI=1`` 时才向 stdout 写 ``@@`` 前缀行；
普通命令行运行完全不发协议行，避免污染终端输出。

    @@P      <pct>|<note>          进度（pct 0-100，note 可省）
    @@STAGE  <stage>|<status>      阶段状态：started / completed / failed
    @@LOG    <level>|<message>     日志（info / warning / error）
    @@DONE   <json>                任务结束：{"ok":true,"output":"..."} 或 {"ok":false,"error":"..."}

★ env 必须每次读取（不缓存成模块级常量）：面板在 import 之后再设环境
  变量也必须生效。保留 UI_MODE 兼容对象供旧写法按布尔使用。
"""

from __future__ import annotations

import json
import os
import sys

UI_ENV = "RT_UI"


def ui_mode() -> bool:
    return os.environ.get(UI_ENV) == "1"


class _UiMode:
    def __bool__(self) -> bool:
        return ui_mode()

    def __repr__(self) -> str:
        return "UI_MODE=%r" % ui_mode()


UI_MODE = _UiMode()


def _write(line: str) -> None:
    if not ui_mode():
        return
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def emit_progress(pct: float, note: str = "") -> None:
    try:
        v = max(0.0, min(100.0, float(pct)))
    except (TypeError, ValueError):
        v = 0.0
    note = (note or "").replace("\r", " ").replace("\n", " ")
    if note:
        _write("@@P %.1f|%s" % (v, note))
    else:
        _write("@@P %.1f" % v)


def emit_stage(stage: str, status: str) -> None:
    _write("@@STAGE %s|%s" % (stage or "", status or ""))


def emit_log(level: str, message: str) -> None:
    lv = (level or "info").lower()
    if lv not in ("info", "warning", "error"):
        lv = "info"
    msg = str(message or "").replace("\r", "").replace("\n", "\\n")
    _write("@@LOG %s|%s" % (lv, msg))


def emit_done(ok: bool, output: str = "", error: str = "") -> None:
    payload = {"ok": bool(ok), "output": str(output or ""), "error": str(error or "")}
    _write("@@DONE " + json.dumps(payload, ensure_ascii=False))
