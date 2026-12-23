#!/usr/bin/env python3
"""构建并打包可发布的游戏版本（本地发布，不上传 git/GitHub）。

默认行为：
  1. 检查 git 工作区、版本 tag、原版 ROM SHA 与构建工具；
  2. 重新编译两版 hook，确认 hook/out 与仓库一致；
  3. 执行标准 rt full 流水线（默认参数，输出到 roms/outputs）；
  4. 校验产物大小/SHA 与 docs/00-总览.md、README.md 基线一致；
  5. 在 dist/release/<version>/ 生成每游戏 zip、SHA256SUMS、release-manifest；
     脚本不把 ROM 复制到其他 .gba 路径，zip 直接读取 roms/outputs 原始产物。

用法：
  python -X utf8 scripts/release/package_release.py --version v2026.12.22
  python -X utf8 scripts/release/package_release.py --version v2026.12.22 --smoke

说明：
  * 默认要求 git 工作区干净；开发自测可用 --allow-dirty（manifest 会标明不干净）。
  * 默认重建两版 hook；--skip-hook-build 仅用于临时调试。
  * 只打包，不自动 git tag / push / gh release；发布命令在结尾打印。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "scripts" / "release" / "games.json"
README_PATH = ROOT / "README.md"
OUTPUT_DIR_REL = "roms/outputs"
TRACKED_HOOK_OUT = ("game.bin", "game_syms.asm")


def log(msg: str) -> None:
    print(msg, flush=True)


def die(msg: str, code: int = 1) -> None:
    print(f"[ERR] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(code)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=ROOT, text=True, encoding="utf-8",
        errors="replace", capture_output=True, check=check,
    )


def git_out(args: list[str], check: bool = True) -> str:
    return git(args, check=check).stdout.strip()


def tool_env() -> dict[str, str]:
    env = os.environ.copy()
    src = str(ROOT / "src")
    old = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = src + (os.pathsep + old if old else "")
    return env


def run_logged(cmd: list[str], *, cwd: Path = ROOT, env: dict | None = None,
               what: str = "") -> subprocess.CompletedProcess:
    log(f"[RUN] {what or ' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=str(cwd), env=env or tool_env(),
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.stdout:
        tail = r.stdout.splitlines()
        for line in tail[-20:]:
            log("  " + line)
    if r.returncode != 0:
        if r.stderr:
            for line in r.stderr.splitlines()[-20:]:
                print("  " + line, file=sys.stderr)
        die(f"命令失败（exit {r.returncode}）：{what or ' '.join(cmd)}")
    return r


def load_games() -> list[dict]:
    data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    games = data.get("games")
    if not isinstance(games, list) or not games:
        die("scripts/release/games.json 没有 games 配置")
    return games


def resolve_version(arg_version: str | None) -> str:
    if arg_version:
        version = arg_version.strip()
    else:
        r = git([ "describe", "--tags", "--exact-match" ], check=False)
        version = r.stdout.strip()
        if r.returncode != 0 or not version:
            die("未指定 --version，且 HEAD 上没有精确匹配的 git tag")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", version):
        die(f"非法版本号/标签名: {version!r}")
    return version


def check_git_state(version: str, allow_dirty: bool) -> dict:
    head = git_out(["rev-parse", "HEAD"])
    branch = git_out(["rev-parse", "--abbrev-ref", "HEAD"])
    subject = git_out(["log", "-1", "--pretty=%s"])
    status = git_out(["status", "--porcelain"])
    if status and not allow_dirty:
        die("git 工作区不干净，请先提交/清理后再发布；开发自测可用 --allow-dirty\n"
            + "\n".join(status.splitlines()[:20]))
    if status and allow_dirty:
        log("[WARN] --allow-dirty：工作区不干净，产物仅供测试打包，不应作为正式发布。")

    tag_ref = f"refs/tags/{version}"
    tag_exists = git(["rev-parse", "--verify", tag_ref], check=False).returncode == 0
    if tag_exists:
        tag_commit = git_out(["rev-list", "-n1", tag_ref])
        if tag_commit != head:
            die(f"tag {version} 指向 {tag_commit[:12]}，不是当前 HEAD {head[:12]}")
    else:
        log(f"[WARN] git tag {version} 尚未创建（打包后可按结尾提示创建）")

    return {
        "commit": head,
        "branch": branch,
        "commit_subject": subject,
        "worktree_clean": not bool(status),
        "status_porcelain": status,
        "tag_exists": tag_exists,
    }


def check_tools_for_build(skip_hook_build: bool) -> None:
    if not (ROOT / "tools" / "armips.exe").is_file():
        die("缺少 tools/armips.exe（发布构建需要 armips）")
    if not skip_hook_build and os.name != "nt":
        die("hook/build.bat 仅支持 Windows；非 Windows 请显式 --skip-hook-build（不用于正式发布）")
    if not skip_hook_build and shutil.which("arm-none-eabi-gcc") is None:
        die("PATH 中没有 arm-none-eabi-gcc，无法重建 hook")


def hook_out_hashes(game: dict) -> dict[str, str]:
    gid = game["game_id"]
    out = ROOT / "configs" / gid / "hook" / "out"
    return {name: sha256_file(out / name)
            for name in TRACKED_HOOK_OUT if (out / name).is_file()}


def build_hooks(games: list[dict], skip_hook_build: bool) -> None:
    if skip_hook_build:
        log("[WARN] --skip-hook-build：跳过 hook 重建（仅调试用）")
        return
    for game in games:
        bat = ROOT / game["hook_build"]
        if not bat.is_file():
            die(f"hook 构建脚本不存在: {game['hook_build']}")
        before = hook_out_hashes(game)
        log(f"[HOOK] 编译 {game['game_id']} ...")
        r = subprocess.run(["cmd", "/c", str(bat)], cwd=str(bat.parent),
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        if r.returncode != 0:
            if r.stdout:
                print(r.stdout[-2000:], file=sys.stderr)
            if r.stderr:
                print(r.stderr[-2000:], file=sys.stderr)
            die(f"{game['hook_build']} 构建失败（exit {r.returncode}）")
        after = hook_out_hashes(game)
        if before != after:
            die(f"{game['game_id']} hook/out 在编译后发生变化；"
                "请检查并提交 game.bin / game_syms.asm 后再发布")
        log(f"[HOOK] {game['game_id']} 编译完成且 hook/out 与仓库一致")


def check_origins(games: list[dict]) -> None:
    for game in games:
        p = ROOT / game["origin_rom"]
        if not p.is_file():
            die(f"原版 ROM 不存在: {game['origin_rom']}")
        actual = sha256_file(p)
        if actual != game["origin_sha256"]:
            die(f"{game['game_id']} 原版 SHA 不符: 期望 {game['origin_sha256']}，实际 {actual}")


def check_readme_links() -> None:
    """发布前检查 README 中的图片链接均存在。"""
    if not README_PATH.is_file():
        die("README.md 不存在")
    text = README_PATH.read_text(encoding="utf-8", errors="replace")
    missing = []
    for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
        rel = m.group(1).strip().replace("\\", "/")
        if not (ROOT / rel).is_file():
            missing.append(rel)
    if missing:
        die("README.md 存在失效图片链接：\n  " + "\n  ".join(missing))


def parse_doc_baseline_sha(game: dict) -> str:
    p = ROOT / game["baseline_doc"]
    if not p.is_file():
        die(f"基线总览文档不存在: {game['baseline_doc']}")
    text = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\|\s*(?:当前\s*)?SHA256\s*\|\s*`([0-9a-fA-F]{64})`\s*\|", text)
    if not m:
        die(f"无法从 {game['baseline_doc']} 解析 SHA256 基线行")
    return m.group(1).lower()


def parse_readme_sha(game: dict) -> str:
    if not README_PATH.is_file():
        die("README.md 不存在")
    text = README_PATH.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    gid = game["game_id"]
    in_section = False
    for line in lines:
        if line.startswith("## "):
            if gid in line:
                in_section = True
                continue
            if in_section:
                break
        if in_section:
            m = re.search(r"当前\s*SHA256\s*\|\s*`([0-9a-fA-F]{64})`", line)
            if m:
                return m.group(1).lower()
    die(f"无法从 README.md 的 {gid} 小节解析当前 SHA256 行")


def build_rom(game: dict) -> str:
    origin = ROOT / game["origin_rom"]
    output = ROOT / game["output_rom"]
    fallback = output.with_name(output.stem + "_new.gba")
    if not origin.is_file():
        die(f"原版 ROM 不存在: {game['origin_rom']}")
    output.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    cmd = [
        sys.executable, "-X", "utf8", "-m", "rt", "full",
        game["origin_rom"], "--seed-only", "--target", "zh-Hans",
        "-o", OUTPUT_DIR_REL,
    ]
    run_logged(cmd, what=f"rt full {game['game_id']}")
    if not output.is_file():
        die(f"流水线未生成产物: {game['output_rom']}")
    if fallback.is_file() and fallback.stat().st_mtime >= t0 - 2:
        die(f"主产物被占用，流水线生成了备用产物 {fallback.name}；"
            "请关闭占用模拟器/程序后重跑")
    if output.stat().st_mtime < t0 - 2:
        die(f"主产物未在本次构建中更新: {game['output_rom']}")
    size = output.stat().st_size
    if size != game["output_size"]:
        die(f"{game['game_id']} 产物大小不符: 期望 {game['output_size']}，实际 {size}")
    out_sha = sha256_file(output)
    doc_sha = parse_doc_baseline_sha(game)
    if doc_sha != out_sha:
        die(f"{game['game_id']} 产物 SHA 与 {game['baseline_doc']} 基线不一致："
            f"产物 {out_sha}，文档 {doc_sha}；请先更新并提交基线文档")
    readme_sha = parse_readme_sha(game)
    if readme_sha != out_sha:
        die(f"{game['game_id']} 产物 SHA 与 README.md 不一致："
            f"产物 {out_sha}，README {readme_sha}；请先更新并提交 README.md")
    log(f"[BUILD] {game['game_id']} OK size={size} sha256={out_sha}")
    return out_sha


def run_smoke(game: dict, scenes: list[str], output_sha: str, timeout: int) -> list[dict]:
    results = []
    for scene in scenes:
        log(f"[SMOKE] {game['game_id']} / {scene} ...")
        cmd = [
            sys.executable, "-X", "utf8", str(ROOT / "bot" / "run.py"),
            game["game_id"], scene, "--timeout", str(timeout),
        ]
        r = subprocess.run(cmd, cwd=str(ROOT), env=tool_env(),
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        if r.returncode != 0:
            if r.stdout:
                print(r.stdout[-3000:], file=sys.stderr)
            if r.stderr:
                print(r.stderr[-3000:], file=sys.stderr)
            die(f"smoke 场景失败: {game['game_id']} / {scene}")
        run_dir = None
        for line in (r.stdout or "").splitlines():
            if "frame-aligned pairs:" in line:
                rest = line.split("frame-aligned pairs:", 1)[1].strip()
                if rest.endswith("manifest.json"):
                    rest = rest[: -len("manifest.json")]
                run_dir = Path(rest.strip())
        if run_dir is None:
            base = ROOT / "work" / game["game_id"] / "bot" / scene
            dirs = []
            if base.is_dir():
                for src_id in base.iterdir():
                    if src_id.is_dir():
                        dirs.extend(x for x in src_id.iterdir()
                                    if x.is_dir() and (x / "manifest.json").is_file())
            if not dirs:
                die(f"smoke 场景未产生输出目录: {game['game_id']} / {scene}")
            run_dir = max(dirs, key=lambda p: p.name)
        mp = run_dir / "manifest.json"
        if not mp.is_file():
            die(f"smoke 场景缺少 manifest.json: {game['game_id']} / {scene}")
        m = json.loads(mp.read_text(encoding="utf-8"))
        rom_sha = (m.get("roms", {}).get("translated") or {}).get("sha256", "")
        pairs = m.get("pairs") or []
        if m.get("status") != "captured":
            die(f"smoke 场景状态异常: {game['game_id']} / {scene}: {m.get('status')}")
        if rom_sha != output_sha:
            die(f"smoke 场景采集的是旧 ROM: {game['game_id']} / {scene} "
                f"manifest={rom_sha} 当前产物={output_sha}")
        if len(pairs) == 0:
            die(f"smoke 场景无对齐帧: {game['game_id']} / {scene}")
        results.append({
            "scene": scene,
            "stamp": run_dir.name,
            "status": "captured",
            "pairs": len(pairs),
            "translated_sha256": rom_sha,
            "note": "脚本只校验帧对齐与产物 SHA；验收仍需按场景清单逐帧看图",
        })
        log(f"[SMOKE] {game['game_id']} / {scene} OK pairs={len(pairs)}")
    return results


def build_readme_text(game: dict, version: str, commit: str, built_at: str,
                      output_sha: str, notes_text: str) -> str:
    fname = Path(game["output_rom"]).name
    return (
        f"{game['title']} 汉化版\n"
        f"版本：{version}\n"
        f"游戏 ID：{game['game_id']}\n"
        f"构建提交：{commit}\n"
        f"构建时间（UTC）：{built_at}\n"
        "\n"
        f"ROM 文件：{fname}\n"
        f"ROM 大小：{game['output_size']} 字节（16MB）\n"
        f"ROM SHA256：{output_sha}\n"
        "\n"
        "校验方法：\n"
        f"  Windows PowerShell: Get-FileHash .\\{fname} -Algorithm SHA256\n"
        f"  Linux/macOS: sha256sum {fname}\n"
        "\n"
        "使用说明：\n"
        "  - 将 .gba 文件放入支持 GBA ROM 的模拟器或烧录卡中运行。\n"
        "  - 本包提供的是完整汉化 ROM（16MB 扩展镜像），不包含原版 ROM。\n"
        "  - 当前版本仅在 bot / mGBA 自动化采集流程中验证，未完成实机与全部烧录卡验证；\n"
        "    使用前请确认设备支持 16MB ROM，并备份原有存档。\n"
        "\n"
        "更新说明：\n"
        f"{notes_text.rstrip()}\n"
    )


def write_release(games: list[dict], version: str, notes_path: Path,
                  out_dir: Path, state: dict, force: bool,
                  smoke_results: dict[str, list[dict]] | None) -> dict:
    if not notes_path.is_file():
        die(f"发布说明不存在: {notes_path}（请创建后重试）")
    notes_text = notes_path.read_text(encoding="utf-8")
    if not notes_text.strip():
        die(f"发布说明为空: {notes_path}")

    release_root = (ROOT / "dist" / "release").resolve()
    try:
        out_dir.resolve().relative_to(release_root)
    except ValueError:
        die(f"输出目录必须位于 dist/release 下: {out_dir}")
    if out_dir.exists() and any(out_dir.iterdir()):
        if not force:
            die(f"输出目录非空: {out_dir}；确认覆盖请加 --force")
        # 仅清理本脚本管理的发布目录
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    version = version
    commit = state["commit"]
    built_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    game_entries = []
    assets = []

    for game in games:
        gid = game["game_id"]
        origin_path = ROOT / game["origin_rom"]
        output_path = ROOT / game["output_rom"]
        output_sha = sha256_file(output_path)
        output_size = output_path.stat().st_size
        if output_size != game["output_size"]:
            die(f"{gid} 产物大小不符: {output_size}")
        asset_name = f"{game['asset_prefix']}_{version}.zip"
        zip_path = out_dir / asset_name
        readme_txt = build_readme_text(
            game, version, commit, built_at, output_sha, notes_text)
        readme_bytes = readme_txt.encode("utf-8")
        hook_bin = ROOT / "configs" / gid / "hook" / "out" / "game.bin"
        build_info = {
            "schema": 1,
            "version": version,
            "commit": commit,
            "built_at_utc": built_at,
            "game_id": gid,
            "title": game["title"],
            "origin_rom": Path(game["origin_rom"]).name,
            "origin_sha256": game["origin_sha256"],
            "output_rom": output_path.name,
            "output_size": output_size,
            "output_sha256": output_sha,
            "hook_game_bin_sha256": sha256_file(hook_bin) if hook_bin.is_file() else "",
            "pipeline": "python -m rt full <origin_rom> --seed-only --target zh-Hans -o roms/outputs",
        }
        build_info_bytes = (json.dumps(
            build_info, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        inner_sums = (
            f"{output_sha}  {output_path.name}\n"
            f"{sha256_bytes(readme_bytes)}  README.txt\n"
            f"{sha256_bytes(build_info_bytes)}  BUILD-INFO.json\n"
        ).encode("utf-8")
        log(f"[ZIP] {asset_name} <- {output_path.name} + README + BUILD-INFO")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=9) as zf:
            # 直接引用流水线原始产物作为 zip 条目；不先复制一份 .gba 到别处
            zf.write(output_path, arcname=output_path.name)
            zf.writestr("README.txt", readme_bytes)
            zf.writestr("BUILD-INFO.json", build_info_bytes)
            zf.writestr("SHA256SUMS.txt", inner_sums)
        asset_sha = sha256_file(zip_path)
        asset_size = zip_path.stat().st_size
        # 重新打开 zip 验证内容
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                die(f"zip 校验失败 {asset_name}: {bad}")
            names = set(zf.namelist())
            expected = {output_path.name, "README.txt", "BUILD-INFO.json", "SHA256SUMS.txt"}
            if names != expected:
                die(f"zip 内容异常 {asset_name}: {sorted(names)}")
            zdata = zf.read(output_path.name)
            if len(zdata) != output_size or sha256_bytes(zdata) != output_sha:
                die(f"zip 内 ROM 与流水线产物不一致: {asset_name}")
        log(f"[ZIP] {asset_name} OK size={asset_size} sha256={asset_sha}")
        assets.append({
            "name": asset_name,
            "size": asset_size,
            "sha256": asset_sha,
        })
        game_entries.append({
            "game_id": gid,
            "title": game["title"],
            "origin_rom": game["origin_rom"],
            "origin_sha256": game["origin_sha256"],
            "output_rom": game["output_rom"],
            "output_size": output_size,
            "output_sha256": output_sha,
            "asset": asset_name,
            "asset_size": asset_size,
            "asset_sha256": asset_sha,
            "baseline_doc_sha256": parse_doc_baseline_sha(game),
            "readme_sha256": parse_readme_sha(game),
            "smoke": (smoke_results or {}).get(gid, []),
        })

    notes_out = out_dir / "RELEASE_NOTES.md"
    notes_out.write_text(notes_text, encoding="utf-8")
    manifest = {
        "schema": 1,
        "version": version,
        "tag": version,
        "tag_exists": state["tag_exists"],
        "commit": state["commit"],
        "branch": state["branch"],
        "commit_subject": state["commit_subject"],
        "worktree_clean": state["worktree_clean"],
        "built_at_utc": built_at,
        "python_version": platform.python_version(),
        "games": game_entries,
        "assets": assets,
        "release_notes": "RELEASE_NOTES.md",
        "checksums_file": "SHA256SUMS.txt",
    }
    manifest_out = out_dir / "release-manifest.json"
    manifest_out.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    checksums = []
    for p in sorted(out_dir.iterdir(), key=lambda x: x.name):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            checksums.append(f"{sha256_file(p)}  {p.name}")
    (out_dir / "SHA256SUMS.txt").write_text(
        "\n".join(checksums) + "\n", encoding="utf-8")
    log(f"[RELEASE] 生成完成: {out_dir}")
    for a in assets:
        log(f"  asset: {a['name']}  size={a['size']}  sha256={a['sha256']}")
    log(f"  manifest: {manifest_out}")
    return manifest


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="本地构建并打包游戏发布版本")
    ap.add_argument("--version", default=None,
                    help="发布版本/tag，例如 v2026.12.22；省略时取 HEAD 精确 tag")
    ap.add_argument("--notes-file", default=None,
                    help="发布说明 Markdown；默认 release/notes/<version>.md")
    ap.add_argument("--out-dir", default=None,
                    help="输出目录；默认 dist/release/<version>")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="允许非干净 git 工作区（仅开发自测，不能正式发布）")
    ap.add_argument("--skip-hook-build", action="store_true",
                    help="跳过 hook build.bat（仅临时调试，不用于正式发布）")
    ap.add_argument("--smoke", action="store_true",
                    help="构建后运行 games.json 指定的 bot smoke 场景")
    ap.add_argument("--smoke-scenes", default=None,
                    help="覆盖 smoke 场景列表（逗号分隔，调试用）")
    ap.add_argument("--smoke-timeout", type=int, default=1800)
    ap.add_argument("--force", action="store_true",
                    help="覆盖已存在的发布输出目录")
    args = ap.parse_args()

    version = resolve_version(args.version)
    notes_path = (Path(args.notes_file) if args.notes_file
                  else ROOT / "release" / "notes" / f"{version}.md")
    if not notes_path.is_absolute():
        notes_path = ROOT / notes_path
    out_dir = (Path(args.out_dir) if args.out_dir
               else ROOT / "dist" / "release" / version)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    if not notes_path.is_file():
        die(f"发布说明不存在: {notes_path}（请创建后重试）")
    if not notes_path.read_text(encoding="utf-8").strip():
        die(f"发布说明为空: {notes_path}")

    state = check_git_state(version, args.allow_dirty)
    if not (ROOT / "LICENSE").is_file():
        log("[WARN] 仓库缺少 LICENSE；公开发布前请先确认授权/许可。")
    games = load_games()
    check_tools_for_build(args.skip_hook_build)
    check_readme_links()
    check_origins(games)
    build_hooks(games, args.skip_hook_build)

    smoke_results: dict[str, list[dict]] = {}
    smoke_scenes_override = None
    if args.smoke_scenes:
        smoke_scenes_override = [s.strip() for s in args.smoke_scenes.split(",") if s.strip()]

    for game in games:
        out_sha = build_rom(game)
        if args.smoke:
            scenes = smoke_scenes_override if smoke_scenes_override is not None else game.get("smoke_scenes", [])
            if scenes:
                smoke_results[game["game_id"]] = run_smoke(
                    game, scenes, out_sha, args.smoke_timeout)

    # 构建后工作区必须没有额外的 tracked 文件变化
    status_after = git_out(["status", "--porcelain"])
    if status_after != state["status_porcelain"]:
        die("构建过程中 git 状态发生变化，请检查生成/修改的文件：\n"
            + "\n".join(status_after.splitlines()[:30]))
    if status_after and not args.allow_dirty:
        die("构建后 git 工作区变脏，请检查生成/修改的文件：\n" + status_after)

    write_release(games, version, notes_path, out_dir, state,
                  args.force, smoke_results)
    log("")
    log("发布打包完成（脚本未执行 git tag / push / GitHub Release）。")
    log("下一步（确认验收和产物后）：")
    log(f'  git tag -a {version} -m "Release {version}"')
    log(f'  git -c http.proxy=http://127.0.0.1:10809 -c https.proxy=http://127.0.0.1:10809 push origin {version}')
    log(f'  $env:HTTPS_PROXY="http://127.0.0.1:10809"; gh release create {version} '
        f'{out_dir}/*.zip {out_dir}/SHA256SUMS.txt {out_dir}/release-manifest.json '
        f'--title "{version}" --notes-file {notes_path}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
