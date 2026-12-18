"""面板后端（pywebview）：配置读写、子进程启停、把表单翻译成命令行。

这一层只做三件事（参考 ShinyRNG app/api.py）：
    1. 配置读写（var/config.json）
    2. 拉起 / 停止 CLI 子进程，把 stdout 逐行转发给前端轮询
    3. 把「动作 + 表单值」翻译成命令行（翻译表在 rt/registry.py）
不 import / 调用 TranslationEngine，算法全部留在 CLI 子进程里。
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from .. import detect, paths, registry

LOG_MAX = 2 * 1024 * 1024
PY = sys.executable

DEFAULT_CFG = {
    "rom": "",
    "output": "",
    "font": "",
    "seed_only": False,
    "provider": "deepseek",
    "model": "",
    "batch_size": "30",
    "workers": "10",
    "action": "full",
    "modules": [],
}
SAFE_KEYS = tuple(DEFAULT_CFG.keys())


def _rotate_log() -> None:
    log = paths.run_log()
    try:
        if log.is_file() and log.stat().st_size > LOG_MAX:
            old = log.with_name("run.log.1")
            if old.is_file():
                old.unlink()
            log.rename(old)
    except OSError:
        pass


def _log_write(text: str) -> None:
    try:
        paths.ensure_dirs()
        with open(paths.run_log(), "a", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass


def _load_cfg() -> dict:
    out = dict(DEFAULT_CFG)
    out["rom"] = str(paths.default_rom()) if paths.default_rom().is_file() else ""
    out["output"] = str(paths.default_output())
    out["font"] = paths.default_font()
    try:
        raw = json.loads(paths.config_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    if isinstance(raw, dict):
        for k in SAFE_KEYS:
            v = raw.get(k)
            if v is not None and v != "":
                out[k] = v
    return out


def _save_cfg(cfg: dict | None) -> dict:
    paths.ensure_dirs()
    data = _load_cfg()
    for k in SAFE_KEYS:
        if cfg and k in cfg and cfg[k] is not None:
            data[k] = cfg[k]
    try:
        paths.config_file().write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
    return data


def _mask_secret(cmd: str) -> str:
    parts = cmd.split()
    out = []
    for p in parts:
        out.append("--api-key=***" if p.startswith("--api-key=") else p)
    return " ".join(out)


def _join_cmd(argv: list[str]) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline(argv)
    return shlex.join(argv)


class Api:
    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.lines: deque[str] = deque()
        self.lock = threading.Lock()
        self.status = "空闲"
        self._stopped = False

    # ── 配置 / 注册表 ────────────────────────────────────────
    def config(self) -> dict:
        return _load_cfg()

    def scenes(self) -> dict:
        return registry.snapshot()

    def save_config(self, cfg: dict) -> dict:
        return {"ok": True, "cfg": _save_cfg(cfg or {})}

    # ── 文件选择 / 识别 ──────────────────────────────────────
    def detect_rom(self, path: str) -> dict:
        info = detect.detect(path)
        if not info:
            return {"ok": False, "game": "", "name": "", "code": "",
                    "implemented": False, "note": "ROM 不存在或无法读取"}
        return info

    def _dialog(self, kind: str):
        import webview
        win = webview.windows[0] if webview.windows else None
        if win is None:
            return None
        if kind == "output":
            d = str(paths.OUTPUTS if paths.OUTPUTS.is_dir() else paths.PROJECT)
            return win.create_file_dialog(webview.FOLDER_DIALOG, directory=d)
        if kind == "font":
            return win.create_file_dialog(
                webview.OPEN_DIALOG, directory=str(paths.PROJECT),
                file_types=("BDF 字体 (*.bdf)", "所有文件 (*.*)"))
        d = str(paths.ORIGIN if paths.ORIGIN.is_dir() else paths.ROMS)
        return win.create_file_dialog(
            webview.OPEN_DIALOG, directory=d,
            file_types=("GBA ROM (*.gba;*.agb)", "所有文件 (*.*)"))

    @staticmethod
    def _first(picked) -> str:
        if not picked:
            return ""
        if isinstance(picked, (list, tuple)):
            return str(picked[0]) if picked else ""
        return str(picked)

    def browse_rom(self) -> dict:
        path = self._first(self._dialog("rom"))
        if not path:
            return {"path": "", "detect": None}
        _save_cfg({"rom": path})
        return {"path": path, "detect": self.detect_rom(path)}

    def browse_font(self) -> dict:
        path = self._first(self._dialog("font"))
        if path:
            _save_cfg({"font": path})
        return {"path": path}

    def browse_output(self) -> dict:
        path = self._first(self._dialog("output"))
        if path:
            _save_cfg({"output": path})
        return {"path": path}

    # ── 任务 ───────────────────────────────────────────────
    def command(self, action: str, params: dict, cfg: dict | None = None,
                game: str = "") -> dict:
        try:
            _save_cfg(cfg or {})
            argv = registry.build_command(action or "full", params or {}, game)
        except (ValueError, KeyError) as e:
            return {"ok": False, "err": str(e)}
        cmd = _join_cmd(argv)
        if os.name == "nt":
            text = f'cd /d "{paths.PROJECT}"\nset PYTHONPATH=%cd%\\src\n{cmd}'
        else:
            text = f'cd "{paths.PROJECT}" && PYTHONPATH=src {cmd}'
        return {"ok": True, "cmd": text, "display": _mask_secret(cmd)}

    def start(self, action: str, params: dict, cfg: dict | None = None,
              game: str = "") -> dict:
        if self.proc is not None and self.proc.poll() is None:
            return {"ok": False, "err": "先等当前任务结束，或者点「停止」。"}
        _save_cfg(cfg or {})
        params = dict(params or {})
        rom = str(params.get("rom") or "").strip()
        if not rom or not Path(rom).is_file():
            return {"ok": False, "err": f"ROM 文件不存在: {rom or '(未填写)'}"}
        game_id = game or ""
        if not game_id:
            info = detect.detect(rom)
            game_id = (info or {}).get("game") or registry.default_game()
        try:
            argv = registry.build_command(action or "full", params, game_id)
        except (ValueError, KeyError) as e:
            return {"ok": False, "err": str(e)}

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"
        env["RT_UI"] = "1"
        env["PYTHONPATH"] = str(paths.SRC) + (
            os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        env["RT_ROM"] = rom
        out = str(params.get("output") or "").strip()
        if out:
            env["RT_OUT"] = out
        font = str(params.get("font") or "").strip()
        if font:
            env["RT_FONT"] = font

        with self.lock:
            self.lines.clear()
        _rotate_log()
        display = _mask_secret(_join_cmd(argv))
        _log_write("\n" + "=" * 72 + "\n")
        _log_write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {display}\n")
        _log_write("=" * 72 + "\n")
        return self._spawn(argv, env, display)

    def _spawn(self, argv: list[str], env: dict, display: str) -> dict:
        self.status = "运行中…"
        self._stopped = False
        try:
            self.proc = subprocess.Popen(
                argv, cwd=str(paths.PROJECT), env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1)
        except OSError as e:
            self.status = "启动失败"
            return {"ok": False, "err": f"{type(e).__name__}: {e}"}
        threading.Thread(target=self._pump, args=(self.proc,), daemon=True).start()
        return {"ok": True, "cmd": display}

    def _pump(self, proc: subprocess.Popen) -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            raw = line.rstrip("\n")
            with self.lock:
                self.lines.append(raw)
            _log_write(raw + "\n")
        proc.wait()
        if self._stopped:
            tail = "[已停止]"
            status = "已停止"
        else:
            tail = f"[结束，退出码 {proc.returncode}]"
            status = "空闲" if proc.returncode == 0 else f"结束（{proc.returncode}）"
        with self.lock:
            self.lines.append(tail)
        _log_write(tail + "\n")
        self.status = status

    def stop(self) -> dict:
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return {"ok": False, "err": "没有在跑的任务"}
        self._stopped = True
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                               capture_output=True, timeout=6)
            else:
                proc.terminate()
        except (OSError, subprocess.SubprocessError):
            try:
                proc.terminate()
            except OSError:
                pass
        _log_write(f"[{time.strftime('%H:%M:%S')}] 用户点了「停止」\n")
        self.status = "已停止"
        return {"ok": True}

    # ── 轮询 / 日志 ────────────────────────────────────────
    def open_log(self) -> dict:
        try:
            log = paths.run_log()
            if not log.is_file():
                return {"ok": False, "err": "还没有日志，先跑一次任务"}
            os.startfile(str(log))          # noqa: S606  仅 Windows
            return {"ok": True}
        except OSError as e:
            return {"ok": False, "err": str(e)}

    def poll(self) -> dict:
        with self.lock:
            lines = list(self.lines)
            self.lines.clear()
        running = self.proc is not None and self.proc.poll() is None
        return {"lines": lines, "running": running, "status": self.status}
