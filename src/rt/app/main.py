"""面板进程入口：开窗口、起 WebView（参考 ShinyRNG app/main.py）。

webview.start(http_server=True) 不能去掉：WebView2 下 file:// 加载页面
子资源/脚本可能失败；本地 http 服务最稳。
"""

from __future__ import annotations

import os
import sys

from .. import paths
from .api import Api


def fit_size() -> tuple[int, int]:
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
        aw, ah = r.right - r.left, r.bottom - r.top
    except Exception:                            # noqa: BLE001
        aw, ah = 1920, 1040
    w = min(1240, max(1000, aw - 120))
    h = min(860, max(640, ah - 90))
    return w, h


def main() -> int:
    try:
        import webview
    except ImportError:
        print("缺少 pywebview：请先执行 `pip install pywebview`", file=sys.stderr)
        return 1

    paths.ensure_dirs()
    api = Api()
    w, h = fit_size()
    dbg = os.environ.get("RT_WEB_DEBUG", "")
    if dbg:
        try:
            webview.settings["REMOTE_DEBUGGING_PORT"] = int(dbg)
        except ValueError:
            webview.settings["REMOTE_DEBUGGING_PORT"] = 9222
        webview.settings["OPEN_DEVTOOLS_IN_DEBUG"] = False

    webview.create_window(
        "ROM 汉化器 · RT",
        str(paths.WEB / "index.html"),
        js_api=api,
        width=w, height=h, x=40, y=24,
        min_size=(960, 640),
        background_color="#15171c",
    )
    webview.start(http_server=True, debug=bool(dbg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
