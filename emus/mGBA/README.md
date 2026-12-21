# emus/mGBA — 模拟器目录

| 文件 | 说明 |
|---|---|
| `mGBA.exe` | mGBA 0.11 dev 单文件（Qt 静态链接，仅依赖 Windows 系统 DLL），复制自 `tools/mgba_dev/mGBA-build-2026-10-19-win64-9157-fd9dc5c2cbf234365068855851107e762fc6211b/mGBA.exe` |
| `portable.ini` | 空文件，启用便携模式：`config.ini`/`qt.ini`/`library.sqlite3` 写在 exe 同目录，不写 `%APPDATA%\mGBA` |
| `.gitignore` | 忽略运行时生成的 `config.ini`/`qt.ini`/`library.sqlite3`/`nointro.sqlite3` |

- 版本（`mGBA.exe --version` 实测）：`0.11-9157-fd9dc5c2c (fd9dc5c2cbf234365068855851107e762fc6211b)`
- SHA256：`531141f4e42d789fb9d284a92ab096925993ac27a9a55c82bc2fdd71c947a395`
- 只有 dev 版带 `--script`（bot 场景 Lua 脚本）；`mGBA-0.10.5` 正式版无 `--script`，不能驱动 bot。
- `bot/run.py`、`scripts/link/run_link.py`、`scripts/gdb/emu_run.py`、`scripts/firered/310_nick_slot_gdb.py`、`scripts/firered/311_party_ewram.py` 的 `find_mgba()` 均优先使用本目录 `emus/mGBA/mGBA.exe`。

## 重建注意（本机环境）

本机仓库根目录带 `Low Mandatory Level` 继承标签时，**直接在仓库根新建目录**会让 `mGBA.exe` 继承 Low 标签，
运行时进程为 Low IL，无法写 `bot/.stage/*.sav`，bot 会卡在 mGBA 弹窗 `Could not open save file`。
重建本目录请在无该标签的位置（如 `C:\code\` 或 `tools\`）建好再移动进来（同卷移动保留原标签），
或以管理员执行 `icacls emus\mGBA /setintegritylevel "(OI)(CI)Medium"`。
