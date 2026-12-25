#!/usr/bin/env python3
"""bot/run.py — 多来源场景采集驱动（从零重写 2026-10-06；2026-12-23 改为 sources）

契约（用户口径）：
  1) 场景脚本 bot/scenes/pokeRS/{scene}.lua 优先，缺失回落 bot/scenes/{gameId}/{scene}.lua，
     经 pokeRS/main.lua 执行；按侧 ROM 传入 BOT_PROFILE（ruby_jp/ruby_us/sapphire_jp/sapphire_us）
  2) 截图落 work/{gameId}/bot/{scene}/{时间}/{source_id}/{number}.png + manifest.json
     source_id 由 bot/source_ids.py 归一化（如 jp / jp-zh / us-zh / jp-zh-chr5122）
  3) 两侧使用**同一份 .sav**，且**不是即时存档**（savestate 基于内存，
     会让 hook 改动不被加载，验收失真）
  4) 本脚本只负责采集；验收见 bot/SKILL.md（子代理看图：撞 UI /
     日文→中文或不丢字 / 文字颜色）

用法：
  python bot/run.py <gameId> <scene> --sources jp,jp-zh,us-zh [--save PATH] [--check]
  （省略 --sources 时默认 jp,jp-zh；--origin/--translated 仅作旧参数兼容）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # 仓库根
BOT = Path(__file__).resolve().parent              # bot/
sys.path.insert(0, str(BOT))

# 日志里有 ⇒ ★ 这类非 GBK 字符；Windows 控制台默认 GBK 会让 print 直接抛
# UnicodeEncodeError 把整个 run 打断（实测踩过）。统一改 UTF-8 + replace。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from winhide import popen_hidden, wait_hidden      # noqa: E402
from source_ids import source_id_for, rom_for_source_id  # noqa: E402

sys.path.insert(0, str(BOT / "tools"))
try:
    from savlib import rebuild as sav_rebuild, parse_position   # noqa: E402
except ImportError:                                             # pragma: no cover
    sav_rebuild = None
    parse_position = None


def save_identity(sav_path: Path):
    """从 .sav 解出「存档身份」与游戏内位置。

    身份 = SaveBlock2 开头的 8 字节（玩家名 + 0xFF 填充）。
    它被传给 bot.lua，在 EWRAM 里做**原样字节搜索**：
      命中 ⇒ 这份存档确实被游戏加载进内存了（读档成功）。
      未命中 ⇒ 只是「文件哈希相同」，游戏其实在新开局 —— 明确报错。
    返回 (ident_hex, pos_dict)；解析失败返回 (None, None)。
    """
    if sav_rebuild is None:
        return None, None
    try:
        logical, _info = sav_rebuild(sav_path.read_bytes())
    except Exception:
        return None, None
    if logical is None:
        return None, None
    return logical[0:8].hex(" "), parse_position(logical)


def file_hash(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def shoots_root(game: str) -> Path:
    """场景截图根目录：work/{gameId}/bot/{scene}/{stamp}/{origin|translated}/

    2026-11-02 由 bot/shoots 迁到 work/{gameId}/bot，与流水线产物同域
    （work/{gameId}/ 下已有 build/、graphic/、translate.build.json），
    一次清理只丢一个 work 目录。
    """
    return ROOT / "work" / game / "bot"


STAMP_RE = re.compile(r"^\d{8}T\d{6}_\d{6}$")


def prune_scene_versions(scene_root: Path, current: Path, keep: int) -> list[str]:
    """每个场景默认只保留最近 keep 个版本（含本次 current）。

    只清理形如 YYYYmmddTHHMMSS_ffffff 的采集目录，不碰其它文件；
    keep <= 0 表示不清理。返回被删目录名。
    """
    if keep <= 0 or not scene_root.is_dir():
        return []
    dirs = [p for p in scene_root.iterdir()
            if p.is_dir() and STAMP_RE.match(p.name)]
    others = sorted((p for p in dirs if p.name != current.name),
                    key=lambda p: p.name, reverse=True)
    # 当前版本永远保留；其余按时间倒序保留前 keep-1 个
    keep_others = set(p.name for p in others[:max(0, keep - 1)])
    removed = []
    for d in dirs:
        if d.name == current.name:
            continue
        if d.name not in keep_others:
            shutil.rmtree(d, ignore_errors=True)
            removed.append(d.name)
    return removed


def find_mgba() -> Path | None:
    # 0) 仓库内单文件（首选，dev 版带 Lua 脚本支持）
    single = ROOT / "emus" / "mGBA" / "mGBA.exe"
    if single.is_file():
        return single
    # 1) 开发版（bot 首选，带 Lua 脚本支持）
    search_roots = [
        ROOT / "tools" / "mgba_dev",
        # sibling checkout used during Rom-Translator bootstrap
        ROOT.parent / "GBA-Rom-Translator" / "tools" / "mgba_dev",
    ]
    for base in search_roots:
        if base.is_dir():
            cands = sorted(base.glob("mGBA-build-*/mGBA.exe"))
            if cands:
                return cands[-1]
    # 2) 发行版（无 --script，不能跑 bot；仅作最后回落）
    cands = sorted((ROOT / "tools").glob("mGBA-*/mGBA.exe"))
    if cands:
        return cands[-1]
    return None


def scene_default_save(game: str, scene: str):
    """场景自带的默认存档（bot/scenes/{game}/saves/scene_saves.json）。

    ★ 为什么需要：不同场景对起点地图有硬要求 ——
      野外场景要 Route118，对话场景必须**室内**（野外草丛按 A 会触发野生
      遭遇，RNG 会让两侧分岔，对照直接失效）。
      把「场景 → 存档」写进仓库，回归时就不用每次记 --save 用哪一份。
    """
    p = BOT / "scenes" / game / "saves" / "scene_saves.json"
    if not p.is_file():
        return None
    try:
        m = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    fn = (m.get("scenes") or {}).get(scene)
    if not fn:
        return None
    q = p.parent / fn
    return q if q.is_file() else None


def detect_region(src: Path) -> str:
    """按真实源 ROM 文件名判断地区；美版汉化/RSC/英文 US 统一走 us。"""
    return "us" if any(k in src.name for k in ("美版", "RSC", "US")) else "jp"


def profile_for(game: str, src: Path, override: str | None = None) -> str:
    """返回该侧 ROM 使用的 profile key：ruby_jp/ruby_us/sapphire_jp/sapphire_us。"""
    if override:
        return override
    region = detect_region(src)
    if game == "POKEMON_RUBY_AXVJ00":
        return f"ruby_{region}"
    if game == "POKEMON_SAPP_AXPJ00":
        return f"sapphire_{region}"
    return ""


def resolve_scene_script(game: str, scene: str):
    """公共场景优先，其次游戏目录旧场景/特例覆盖。返回 (path, scope)。"""
    common = BOT / "scenes" / "pokeRS" / f"{scene}.lua"
    if common.is_file():
        return common, "pokeRS"
    own = BOT / "scenes" / game / f"{scene}.lua"
    return own, "game"


def resolve_entry(game: str) -> Path:
    common = BOT / "scenes" / "pokeRS" / "main.lua"
    if common.is_file():
        return common
    return BOT / "scenes" / game / "main.lua"


def resolve_shared_save(args, rom_paths):
    """所有来源必须使用同一份 .sav。返回 (path, sha256, ident_hex, pos_dict)。"""
    if args.save:
        p = Path(args.save)
        if not p.is_file():
            raise SystemExit(f"[ERR] --save 指定的存档不存在: {p}")
        ident, pos = save_identity(p)
        return p, file_hash(p), ident, pos

    default = scene_default_save(args.gameId, args.scene)
    if default is not None:
        print(f"[bot] 使用场景默认存档: {default.name}")
        ident, pos = save_identity(default)
        return default, file_hash(default), ident, pos

    savs = [p.with_suffix(".sav") for p in rom_paths]
    have = [(rom, sav) for rom, sav in zip(rom_paths, savs) if sav.is_file()]
    if have:
        if len(have) != len(savs):
            raise SystemExit("[ERR] 只有部分来源有同名 .sav，无法证明同一场景；请用 --save")
        hashes = [file_hash(sav) for _, sav in have]
        if len(set(hashes)) > 1:
            lines = "\n".join(
                f"      {rom.name}: {sav} sha256={h[:12]}"
                for (rom, sav), h in zip(have, hashes))
            raise SystemExit(
                "[ERR] 各来源同名 .sav 内容不同，无法证明同一场景。\n"
                f"{lines}\n      请用 --save <同一份.sav> 重新采集")
        ident, pos = save_identity(have[0][1])
        return have[0][1], hashes[0], ident, pos
    print("[bot] 警告：各来源均无 .sav（全新开局），无法证明同一场景")
    return None, None, None, None


def prepare_rom(src: Path, workdir: Path, shared_save: Path | None):
    """把 ROM（和共用的 .sav）复制进本侧独立目录，互不污染。

    ★ 存档尺寸必须对齐到 mGBA 认的规格，否则**静默不加载**（游戏从冷启动跑，
      看起来像"按键没用"，实测表现为「一直停在标题/开场」）。
      GBA flash 存档 = **131072 字节（128KB）**；
      实测 road.sav 是 131088 字节（多 16 字节元数据）⇒ 必须裁掉。
    """
    workdir.mkdir(parents=True, exist_ok=True)
    staged = workdir / "run.gba"
    shutil.copyfile(src, staged)

    save_sha = None
    if shared_save is not None:
        raw = shared_save.read_bytes()
        FLASH = 131072                      # 128KB，GBA flash 标准尺寸

        if len(raw) > FLASH:
            # 常见情形：工具写了 16 字节头 ⇒ 去掉尾部多余（元数据通常在末尾）
            raw = raw[:FLASH]
        elif len(raw) < FLASH:
            raw = raw + bytes(FLASH - len(raw))

        dst = workdir / "run.sav"
        dst.write_bytes(raw)
        save_sha = file_hash(dst)
        print(f"[bot] 存档已对齐: {shared_save.name} "
              f"{shared_save.stat().st_size}B -> {len(raw)}B")

    return staged, save_sha


def _wait_with_watchdogs(proc, side, output_dir, timeout, probe=None):
    """轮询等待 mGBA，三种异常都立即杀进程并报错：

    1. 崩溃弹窗（Crash / Jumped to invalid address）—— 秒级发现；
    2. scene.log 长时间无增长（模拟停摆/死循环）—— 默认 60s，可用
       BOT_STALL_TIMEOUT 覆盖；
    3. 总超时（原 wait_hidden 语义）。
    """
    from winhide import find_crash_dialog

    log = output_dir / "scene.log"
    stall = float(os.environ.get("BOT_STALL_TIMEOUT", "30"))
    t0 = time.time()
    last_change = t0
    last_size = -1

    def _kill():
        proc.kill()
        if probe is not None:
            probe.stop()

    while True:
        rc = proc.poll()
        if rc is not None:
            return rc
        now = time.time()

        if now - t0 > timeout:
            _kill()
            raise SystemExit(f"[ERR] {side} emulator timeout ({timeout}s)")

        crash = find_crash_dialog(proc.pid)
        if crash:
            _kill()
            raise SystemExit(
                f"[ERR] {side} emulator crashed: {crash}（已杀进程，不再干等）")

        try:
            size = log.stat().st_size
            if size != last_size:
                last_size = size
                last_change = now
        except FileNotFoundError:
            pass

        if now - last_change > stall:
            _kill()
            tail = ""
            try:
                tail = "\n".join(
                    log.read_text(encoding="utf-8", errors="replace").splitlines()[-8:])
            except OSError:
                pass
            raise SystemExit(
                f"[ERR] {side} emulator stalled: scene.log 已 {stall:.0f}s 无增长"
                f"（模拟停摆/死循环；崩溃弹窗未截获时也走这条）\n{tail}")

        time.sleep(0.5)


def run_side(side, source, output_dir, scene, game, mgba,
             ident_hex=None, pos_desc=None, timeout=900, rom_is_us=False,
             profile="", scene_path=None, entry_path=None,
             gdb_points=None, gdb_port=2345, gdb_timeout=90.0, gdb_watch=None,
             gdb_rwatch=None, source_id=""):
    output_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        BOT_ROOT=str(BOT),
        BOT_GAME_ID=game,
        BOT_SCENE=scene,
        BOT_SIDE=side,
        BOT_OUTPUT=str(output_dir),
        BOT_ROM=str(source),
        # 美版/英文参考 ROM 标记：staged 路径固定是 run.gba，且中文文件名在
        # Windows mGBA(Lua) 的 os.getenv 下走 ANSI 代码页；由 Python 侧按原始
        # ROM 名算好 ASCII 标记传入。
        BOT_ROM_IS_US=("1" if rom_is_us else "0"),
        BOT_PROFILE=profile or "",
        BOT_SOURCE_ID=source_id or side,
        BOT_SCENE_PATH=str(scene_path) if scene_path else "",
        BOT_SAV_PROOF=ident_hex or "",
        BOT_SAV_POS=pos_desc or "",
    )
    entry = entry_path if entry_path is not None else (
        BOT / "scenes" / "pokeRS" / "main.lua"
        if (BOT / "scenes" / "pokeRS" / "main.lua").is_file()
        else BOT / "scenes" / game / "main.lua"
    )
    # 静音：命令行覆盖优先于 config.ini。volume=0 是兜底 —— 个别版本 mute 只在
    # 音频设备初始化时读一次，被 -C 覆盖后仍会按 volume 出声。
    command = [str(mgba), "--script", str(entry),
               "-C", "fpsTarget=600",
               "-C", "mute=1",
               "-C", "volume=0",
               "-C", "audioSync=0"]
    if gdb_points or gdb_watch or gdb_rwatch:
        # -g：启动即开 GDB stub 并**暂停**等连接（mGBA 语义），
        # 所以探针线程必须马上连上并 cont，否则 Lua 脚本一帧都推不动。
        # ★ `-g` 在 mGBA 里是**无参数开关**（`-g, --gdb  Start GDB session
        #  (default port 2345)`）。写成 `-g 2345` 会把 "2345" 当成 ROM 路径，
        # mGBA 直接报错退出、stub 根本没起来（2026-11-11 实测踩过）。
        command += ["-g"]
        if gdb_port != 2345:
            command += ["-C", f"gdb.port={gdb_port}"]
    command.append(str(source))
    env.setdefault("SDL_AUDIODRIVER", "dummy")
    print(f"[bot] {source_id or side}: {source} -> {output_dir}", flush=True)

    probe = None
    if gdb_points or gdb_watch:
        from gdbprobe import ProbeSession, load_origin
        probe = ProbeSession(
            out_dir=output_dir,
            game=game,
            functions=gdb_points or "",
            port=gdb_port,
            origin=load_origin(game),
            watch_addrs=gdb_watch,
            rwatch_addrs=gdb_rwatch,
        )

    proc = popen_hidden(command, cwd=str(output_dir), env=env)
    if probe is not None:
        probe.start()
        print(f"[bot] {side} GDB 探针: {gdb_points} @127.0.0.1:{gdb_port}"
              f" -> {output_dir / 'gdb_probe.log'}", flush=True)
    try:
        rc = _wait_with_watchdogs(proc, side, output_dir, timeout, probe)
    except subprocess.TimeoutExpired:
        proc.kill()
        if probe is not None:
            probe.stop()
        raise SystemExit(f"[ERR] {side} emulator timeout ({timeout}s)")
    if probe is not None:
        # mGBA 已退出：给探针把最后一条 cont 的错误收掉，再确认它真的连上过
        probe.wait(proc, timeout=gdb_timeout)
        if not probe.connected:
            detail = "；".join(probe.errors) or "(无错误信息)"
            raise SystemExit(
                f"[ERR] {side} GDB 探针没连上 stub（因此这一侧没有跑起来）：{detail}")
        print(f"[bot] {side} GDB 命中 {probe.hits} 次 -> {output_dir / 'gdb_probe.log'}",
              flush=True)

    log = output_dir / "scene.log"
    text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""

    # ── Lua 脚本失败识别（2026-11-05 新增）───────────────────────────────
    # 存在理由：`emu_run.py` 那套三层校验是给研究脚本用的，bot 这边只查
    # "done f="。实测踩过的坑：
    #   · mGBA 的 emu:exit/stop/pause 在这个版本里是 nil，脚本报错后**进程
    #     不会自己退出**，只能靠外部超时终止 —— 于是「跑到超时」和「正常
    #     跑完」在返回码上分不出来；
    #   · 脚本 xpcall 捕获到错误后仍可能写出部分截图，目录非空 ⇒ 不能只看
    #     「有没有 png」。
    # 所以这里做三重显式判据，任一命中就报错退出，不静默继续。
    lua_err = [l.strip() for l in text.splitlines()
               if re.search(r"\[ERR\]|\[LUA-ERROR\]|xpcall|attempt to (call|index)",
                            l, re.I)]
    if lua_err:
        raise SystemExit(
            f"[ERR] {side} Lua 脚本报错（{len(lua_err)} 行）：\n      "
            + "\n      ".join(lua_err[:5]))

    if "done f=" not in text:
        tail = "\n".join(text.splitlines()[-6:])
        raise SystemExit(f"[ERR] {side} did not finish (rc={rc})\n{tail}")

    # 截图数校验：manifest 尚未生成，这里先按 index.csv 行数比
    idx = output_dir / "index.csv"
    n_shots = len([p for p in output_dir.glob("*.png")])
    n_index = 0
    if idx.is_file():
        n_index = sum(1 for l in idx.read_text(encoding="utf-8", errors="replace")
                      .splitlines() if l.split(",")[0:1] and l.split(",")[0].isdigit())
    if n_index and n_shots < n_index:
        raise SystemExit(
            f"[ERR] {side} 截图缺失：index.csv 记了 {n_index} 步，"
            f"目录里只有 {n_shots} 张 png（脚本中途失败）")

    # ── 读档证明：没有它，这一侧的每一张截图都是可疑的 ──────────────────
    if ident_hex:
        if "[PROVE] OK" in text:
            line = next((l for l in text.splitlines() if "[PROVE] OK" in l), "")
            print(f"[bot] {side} 读档证明通过: {line.strip()}")
        else:
            reason = next((l for l in text.splitlines() if "[PROVE]" in l),
                          "(scene.log 里没有 [PROVE] 记录 —— 场景脚本没调用 prove())")
            raise SystemExit(
                f"[ERR] {side} 读档证明失败：存档没有被游戏加载，"
                f"本侧对照无效。\n      {reason.strip()}")

    # ── settle 超时统计：超时的截图是过渡帧，不应作为验收依据 ─────────────
    to = sum(1 for l in text.splitlines() if "[SETTLE] TIMEOUT" in l)
    if to:
        print(f"[bot] {side} 警告：{to} 次 settle 超时（画面持续变化，按超时继续）")
    return rc


def read_side(folder: Path):
    """读一侧的 index.csv（列名固定）。"""
    p = folder / "index.csv"
    if not p.is_file():
        return {}
    out = {}
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split(",")
        if len(parts) < 9 or not parts[0].isdigit():
            continue
        out[int(parts[0])] = {"frame": int(parts[1]), "name": parts[2]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("gameId")
    ap.add_argument("scene")
    ap.add_argument("--sources", nargs="+", default=None, metavar="SOURCE_ID",
                    help="来源 id 列表（逗号或空格分隔），如 "
                         "jp,jp-zh,us-zh,jp-zh-chr5122；省略时 jp,jp-zh")
    ap.add_argument("--rom", action="append", default=[], metavar="ID=PATH",
                    help="覆盖某个 source_id 对应的 ROM 路径，可重复")
    ap.add_argument("--origin", help="（兼容旧用法）jp ROM 路径覆盖")
    ap.add_argument("--translated", help="（兼容旧用法）jp-zh ROM 路径覆盖")
    ap.add_argument("--save", help="所有来源共用的 .sav 路径（非即时存档）")
    ap.add_argument("--origin-profile", default=None,
                    help="jp 侧 profile 覆盖（ruby_jp/ruby_us/sapphire_jp/sapphire_us）")
    ap.add_argument("--translated-profile", default=None,
                    help="其它来源 profile 覆盖（同上）")
    ap.add_argument("--mgba")
    ap.add_argument("--check", action="store_true", help="只校验输入，不起模拟器")
    ap.add_argument("--no-prove", action="store_true",
                    help="跳过读档证明闸门（仅用于不采集对照的诊断场景）")
    ap.add_argument("--keep-sav", action="store_true",
                    help="把运行结束后的 run.sav 保留到 <source_id>/final.sav")
    ap.add_argument("--keep-versions", type=int, default=10, metavar="N",
                    help="每个场景默认只保留最近 N 个采集版本（含本次；默认 10；<=0 不清理）")
    ap.add_argument("--timeout", type=int, default=900, help="单个来源模拟器超时（秒）")
    ap.add_argument("--gdb", dest="gdb_points", default=None, metavar="点[,点]",
                    help="GDB 探针点名（逗号分隔），命中落 <source_id>/gdb_probe.log")
    ap.add_argument("--gdb-port", type=int, default=2345, help="GDB stub 端口")
    ap.add_argument("--gdb-watch", default=None, metavar="ADDR[,ADDR]",
                    help="写 watchpoint（Z2）")
    ap.add_argument("--gdb-rwatch", default=None, metavar="ADDR[,ADDR]",
                    help="读 watchpoint（Z3）")
    ap.add_argument("--gdb-side", default="both",
                    help="origin / translated / both 或具体 source_id；默认 both")
    args = ap.parse_args()

    game, scene = args.gameId, args.scene
    for v in (game, scene):
        if not all(c.isalnum() or c in "_-" for c in v):
            raise SystemExit(f"[ERR] 非法标识符: {v}")

    rom_over = {}
    for spec in args.rom:
        if "=" not in spec:
            raise SystemExit(f"[ERR] --rom 需要 ID=PATH，收到: {spec}")
        k, v = spec.split("=", 1)
        rom_over[k.strip()] = Path(v.strip())

    if args.sources:
        raw = []
        for tok in args.sources:
            raw.extend(x.strip() for x in tok.split(",") if x.strip())
        sids = raw
    else:
        orig = Path(args.origin) if args.origin else ROOT / "roms" / "origin" / f"{game}.gba"
        if args.translated:
            trans = Path(args.translated)
        else:
            primary = ROOT / "roms" / "outputs" / f"{game}_translated.gba"
            alt = ROOT / "roms" / "outputs" / f"{game}_translated_new.gba"
            cands = [p for p in (primary, alt) if p.is_file()]
            trans = max(cands, key=lambda p: p.stat().st_mtime) if cands else primary
        sids = [source_id_for(orig), source_id_for(trans)]
        rom_over.setdefault(sids[0], orig)
        rom_over.setdefault(sids[1], trans)
    sids = list(dict.fromkeys(sids))
    if not sids:
        raise SystemExit("[ERR] 未指定任何 source")

    resolved = []
    for sid in sids:
        if sid in rom_over:
            rom = rom_over[sid]
        else:
            try:
                rom = rom_for_source_id(sid, game, ROOT)
            except ValueError as e:
                raise SystemExit(f"[ERR] {e}；可用 --rom {sid}=PATH 覆盖")
        if not rom.is_file():
            raise SystemExit(f"[ERR] {sid} ROM 不存在: {rom}")
        resolved.append((sid, rom))

    scene_script, scene_scope = resolve_scene_script(game, scene)
    entry = resolve_entry(game)
    mgba = Path(args.mgba) if args.mgba else find_mgba()
    if not scene_script.is_file():
        raise SystemExit(
            f"[ERR] 场景脚本不存在: 已查 {BOT / 'scenes' / 'pokeRS' / (scene + '.lua')} "
            f"与 {BOT / 'scenes' / game / (scene + '.lua')}")
    if not entry.is_file():
        raise SystemExit(f"[ERR] 入口不存在: {entry}")
    if mgba is None or not mgba.is_file():
        raise SystemExit("[ERR] 未找到 mGBA.exe（emus/mGBA/mGBA.exe 或 tools/mgba_dev/mGBA-build-*/）")

    shared_save, shared_sha, ident_hex, pos = resolve_shared_save(
        args, [rom for _, rom in resolved])
    pos_desc = f"{pos['map_name']}:{pos['x']}:{pos['y']}" if pos else None
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S_%f")
    run_dir = shoots_root(game) / scene / stamp

    if args.check:
        print(f"[check] scene      : {scene_script}")
        print(f"[check] entry      : {entry}")
        print(f"[check] mGBA       : {mgba}")
        for sid, rom in resolved:
            print(f"[check] source     : {sid} -> {rom}")
        print(f"[check] 输出目录   : {run_dir}")
        if shared_save:
            print(f"[check] shared sav : {shared_save} sha256={shared_sha[:16]}")
        if ident_hex:
            print(f"[check] 存档身份   : {ident_hex}  （用于读档证明）")
        if pos_desc:
            print(f"[check] 存档位置   : {pos_desc}")
        return 0

    manifest = {
        "schema": 4,
        "gameId": game,
        "scene": scene,
        "timestamp": stamp,
        "source_ids": sids,
        "scene_script": str(scene_script),
        "scene_scope": scene_scope,
        "contract": {
            "root": str(shoots_root(game)),
            "pattern": "work/{gameId}/bot/{scene}/{YYYYmmddTHHMMSS_ffffff}"
                       "/{source_id}/{NNN}.png",
            "number": "场景步骤序号，001 起，各来源同号为一组",
            "timing": "状态驱动：每步之后等画面连续 K 帧不变（settle）才推进",
        },
        "dumps": {
            "vram": {"addr": "0x06000000", "len": 0x18000},
            "pal": {"addr": "0x05000000", "len": 0x400},
            "io": {"addr": "0x04000000", "len": 0x60},
            "oam": {"addr": "0x07000000", "len": 0x400},
            "ram": [
                {"addr": "0x02000000", "len": 0x40000, "name": "EWRAM"},
                {"addr": "0x03000000", "len": 0x8000, "name": "IWRAM"},
            ],
            "ram_note": "ram.bin = 上面 ram 数组按顺序拼接，共 294912 字节",
        },
        "shared_save": {
            "path": str(shared_save) if shared_save else None,
            "sha256": shared_sha,
            "identity_hex": ident_hex,
            "position": pos_desc,
            "note": "同一份 .sav 复制到各来源侧，非即时存档；"
                    "identity_hex 在 EWRAM 里被搜索以证明存档确实被加载",
        },
        "sources": {},
        "roms": {},
        "pairs": [],
    }

    def want_gdb(sid):
        gs = args.gdb_side or "both"
        if gs in ("both", "", sid):
            return True
        if gs == "origin":
            return sid == "jp"
        if gs == "translated":
            return sid != "jp"
        return False

    for sid, src in resolved:
        side_dir = run_dir / sid
        role = "origin" if sid == "jp" else "translated"
        tmp = ROOT / "bot" / ".stage" / f"{sid}_{stamp}"
        tmp.mkdir(parents=True, exist_ok=True)
        try:
            staged, save_sha = prepare_rom(src, tmp, shared_save)
            override = args.origin_profile if sid == "jp" else args.translated_profile
            profile = profile_for(game, src, override)
            rom_is_us = profile.endswith("_us") if profile else any(
                k in src.name for k in ("美版", "RSC", "US"))
            print(f"[bot] {sid} profile: {profile or '(legacy)'}")
            run_side(role, staged, side_dir, scene, game, mgba,
                     rom_is_us=rom_is_us,
                     profile=profile,
                     scene_path=scene_script,
                     entry_path=entry,
                     ident_hex=None if args.no_prove else ident_hex,
                     pos_desc=pos_desc,
                     timeout=args.timeout,
                     source_id=sid,
                     gdb_points=((args.gdb_points or "") or None)
                                 if want_gdb(sid) else None,
                     gdb_watch=([int(x, 16) for x in args.gdb_watch.split(",") if x.strip()]
                                if (args.gdb_watch and want_gdb(sid)) else None),
                     gdb_rwatch=([int(x, 16) for x in args.gdb_rwatch.split(",") if x.strip()]
                                 if (args.gdb_rwatch and want_gdb(sid)) else None),
                     gdb_port=args.gdb_port,
                     gdb_timeout=max(60.0, float(args.timeout) / 4))
            info = {
                "path": str(src), "sha256": file_hash(src),
                "source_id": sid, "dir": sid,
                "save_sha256": save_sha,
                "profile": profile,
                "rom_is_us": bool(rom_is_us),
            }
            manifest["sources"][sid] = info
            manifest["roms"][sid] = info
            if args.keep_sav:
                sav = tmp / "run.sav"
                if sav.is_file():
                    out_sav = side_dir / "final.sav"
                    shutil.copyfile(sav, out_sav)
                    print(f"[bot] {sid} 运行结束存档已保留: {out_sav} "
                          f"({out_sav.stat().st_size}B)")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # 兼容旧工具：提供 origin/translated 别名（优先 jp / jp-zh）
    origin_sid = "jp" if "jp" in sids else sids[0]
    trans_sid = ("jp-zh" if "jp-zh" in sids else
                 next((x for x in sids if x != origin_sid), origin_sid))
    manifest["roms"]["origin"] = manifest["sources"][origin_sid]
    manifest["roms"]["translated"] = manifest["sources"][trans_sid]

    idxs = {sid: read_side(run_dir / sid) for sid in sids}
    common = set.intersection(*(set(idx) for idx in idxs.values())) if idxs else set()
    for seq in sorted(common):
        step = next((idxs[sid][seq].get("name") for sid in sids
                     if idxs[sid][seq].get("name")), "")
        frames = {sid: f"{sid}/{seq:03d}.png" for sid in sids}
        manifest["pairs"].append({
            "number": seq,
            "scene_step": step,
            "frames": frames,
            "frame": {sid: idxs[sid][seq].get("frame") for sid in sids},
            "origin": frames[origin_sid],
            "translated": frames[trans_sid],
            "origin_frame": idxs[origin_sid][seq].get("frame"),
            "translated_frame": idxs[trans_sid][seq].get("frame"),
        })
    manifest["status"] = "captured"
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    n = len(manifest["pairs"])
    print(f"[bot] {n} frame-aligned pairs: {run_dir / 'manifest.json'}")
    print("[bot] capture only — review with bot/SKILL.md (no verify.py)")
    removed = prune_scene_versions(run_dir.parent, run_dir, args.keep_versions)
    if removed:
        print(f"[bot] 版本保留 keep={args.keep_versions}: 删除旧版本 {len(removed)} 个 "
              f"({', '.join(removed[:3])}{' ...' if len(removed) > 3 else ''})")
    return 0 if n else 1

if __name__ == "__main__":
    raise SystemExit(main())
