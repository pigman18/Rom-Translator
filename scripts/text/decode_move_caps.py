#!/usr/bin/env python3
"""解码 move_use_texts 场景的 [CAP] 显示串，并对比我方 / 美版汉化参考。

用法:
  python scripts/text/decode_move_caps.py <scene.log> [--encoding auto|us|cn|jp]
  python scripts/text/decode_move_caps.py --diff <our_scene.log> <us_scene.log>

说明:
  - 我方（JP 底 ROM 汉化）中文为 `F7 00 HI LO`（4 字节 PMRJP 字形码），
    其余单字节沿用原版字符表；FE 换行。
  - 美版汉化参考中文为 2 字节大端 PMRUS 字形码（HI < 0x80），
    玩家名等旧字符为 >=0x80 的单字节。
  - 两个汉化 ROM 的汉字码共用 configs/<game>/charmap.txt。
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHARMAP = ROOT / "configs" / "POKEMON_RUBY_AXVJ00" / "charmap.txt"


# runtime CHS Normal F7 标点插槽（由 scripts/font/patch_font_punct.py 补字，不在 charmap.txt）
EXTRA_F7 = {0x1E5E: "，", 0x1E63: "、", 0x1E9B: "；"}


def load_charmap(path=CHARMAP):
    cm = dict(EXTRA_F7)
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if "=" not in line or line.startswith("#") or line.startswith("@"):
            continue
        k, v = line.split("=", 1)
        try:
            cm[int(k.strip(), 16)] = v
        except ValueError:
            continue
    return cm


CM = load_charmap()


# 我方日版底 ROM 的单字节标点是日版 JP PCS 码位，与美版参考码位不同但字形相同
JP_PUNCT = {
    0xAD: "。", 0xAB: "！", 0xAC: "？", 0xF0: "：",
    0xB0: "…", 0xAE: "ー", 0xAF: "·",
    0xB3: "「", 0xB4: "」", 0xB1: "『", 0xB2: "』", 0xBA: "/",
}


def decode_cn_f7(bs):
    out, i = [], 0
    while i < len(bs):
        b = bs[i]
        if b == 0xF7 and i + 3 < len(bs) and bs[i + 1] == 0:
            code = (bs[i + 2] << 8) | bs[i + 3]
            out.append(CM.get(code, f"[{code:04X}]"))
            i += 4
        elif b == 0xFE:
            out.append("\n")
            i += 1
        elif b == 0xFF:
            break
        else:
            out.append(JP_PUNCT.get(b, CM.get(b, f"<{b:02X}>")))
            i += 1
    return "".join(out)


def decode_cn_us(bs):
    out, i = [], 0
    while i < len(bs):
        b = bs[i]
        if b == 0xFE:
            out.append("\n")
            i += 1
        elif b == 0xFF:
            break
        elif b == 0xFD and i + 1 < len(bs):
            out.append(f"{{FD{bs[i + 1]:02X}}}")
            i += 2
        elif (1 <= b <= 0x1E and i + 1 < len(bs)
              and ((b << 8) | bs[i + 1]) in CM):
            code = (b << 8) | bs[i + 1]
            out.append(CM[code])
            i += 2
        else:
            out.append(CM.get(b, f"<{b:02X}>"))
            i += 1
    return "".join(out)


def decode_jp(bs):
    """日文 PCS 常用区间（平假名/片假名/数字/拉丁/标点）的保守解码。"""
    hira = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
    kata = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
    out, i = [], 0
    while i < len(bs):
        b = bs[i]
        if b == 0xFE:
            out.append("\n")
            i += 1
            continue
        if b == 0xFF:
            break
        if 0x01 <= b <= 0x32 and b - 1 < len(hira):
            out.append(hira[b - 1])
        elif 0x33 <= b <= 0x32 + 1 + len(kata) and b - 0x33 < len(kata):
            out.append(kata[b - 0x33])
        elif 0xA0 <= b <= 0xA9:
            out.append(str(b - 0xA0))
        elif 0xAA <= b <= 0xB3:
            out.append(chr(ord("A") + b - 0xAA))
        elif 0xB4 <= b <= 0xBD:
            out.append(chr(ord("a") + b - 0xB4))
        elif b == 0xAB:
            out.append("！")
        elif b == 0xAC:
            out.append("？")
        elif b == 0xB0:
            out.append(".")
        elif b == 0xB1:
            out.append("-")
        elif b == 0xAE:
            out.append("…")
        elif b == 0x3A:
            out.append("げ")
        elif b == 0x37:
            out.append("。")
        elif b == 0x00:
            out.append(" ")
        else:
            out.append(CM.get(b, f"<{b:02X}>"))
        i += 1
    return "".join(out)


CAP_RE = re.compile(
    r"\[CAP\] f=(\d+) name=([A-Za-z0-9_]+) state=\d+ idx=\d+ txt=([0-9A-F ]+)"
)


def parse_caps(log_path):
    caps = []
    for line in Path(log_path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = CAP_RE.search(line)
        if m:
            caps.append((int(m.group(1)), m.group(2), m.group(3).strip()))
    return caps


def guess_encoding(log_path, caps):
    lp = str(log_path).replace("\\", "/")
    if "/origin/" in lp:
        return "jp"
    for _, _, h in caps:
        if " F7 00 " in " " + h + " ":
            return "cn"
    return "us"


DECODERS = {"cn": decode_cn_f7, "us": decode_cn_us, "jp": decode_jp}


def decode_caps(caps, enc):
    fn = DECODERS[enc]
    return [(f, n, h, fn(bytes.fromhex(h))) for f, n, h in caps]


def cmd_diff(our_log, us_log):
    our = decode_caps(parse_caps(our_log), guess_encoding(our_log, parse_caps(our_log)))
    us = decode_caps(parse_caps(us_log), guess_encoding(us_log, parse_caps(us_log)))
    our_by = {}
    for f, n, h, t in our:
        our_by.setdefault(n.split("_")[0], []).append(t)
    us_by = {}
    for f, n, h, t in us:
        us_by.setdefault(n.split("_")[0], []).append(t)
    for mv in sorted(set(our_by) | set(us_by)):
        a, b = our_by.get(mv, []), us_by.get(mv, [])
        print(f"=== {mv}  我方 {len(a)}  参考 {len(b)}")
        for i in range(max(len(a), len(b))):
            ta = a[i] if i < len(a) else "-"
            tb = b[i] if i < len(b) else "-"
            print(f"  [{i+1}] 我: {ta!r}")
            print(f"      参: {tb!r}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log", nargs="?")
    ap.add_argument("--encoding", choices=["auto", "us", "cn", "jp"], default="auto")
    ap.add_argument("--diff", nargs=2, metavar=("OUR_LOG", "US_LOG"))
    ap.add_argument("--json")
    args = ap.parse_args()
    if args.diff:
        cmd_diff(*args.diff)
        return
    caps = parse_caps(args.log)
    enc = args.encoding if args.encoding != "auto" else guess_encoding(args.log, caps)
    for f, n, h, t in decode_caps(caps, enc):
        print(f"{n:12s} f={f:6d} {t}")
    if args.json:
        import json
        Path(args.json).write_text(
            json.dumps(
                [{"frame": f, "name": n, "hex": h, "text": t}
                 for f, n, h, t in decode_caps(caps, enc)],
                ensure_ascii=False, indent=1),
            encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(__doc__)
        sys.exit(1)
    main()
