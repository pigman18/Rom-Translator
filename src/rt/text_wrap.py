# [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
# 文档114: 旧逻辑把 14 字预算缩为 13 字并把 `\l` 当 0 宽 token 会拆词跨页；现用「重复上一行」模拟原版卷行翻页，与美版/第三方分页一致。

"""Auto line-wrapping for translated GBA Pokemon text.

配置只写 ``word_count``（一行最多汉字个数，缺省 14）。中文 12px 步进下
直接以 ``word_count`` 作为每行最大全角单位数（对白窗实测 14 字可放下；
旧的 ``14→13`` 换算会拆坏 14 字行，已移除），无需 ``wrap_width_px``。
各说明模块的 ``word_count`` 按实测文本框像素宽配置：道具说明 8（白框
101px）、招式说明/华丽大赛 12（148px）、特性说明 12（148px）、图鉴说明 16（208px）。
说明模块（``wrap_pages=False``）按真实字形像素宽度字符级折行：汉字/F7 的 ``，``
12px，ASCII 数字/字母与日版单字节标点 ``。`` 等 8px，预算 ``word_count×12``；
对话模块仍按 ``word_count`` 全角单位折行。

Shop / item-desc boxes only honor ``FE`` (``\\n``); ``FB`` (``\\p``) does not
page-clear — set ``wrap_pages=False`` + ``max_lines`` for those modules.
"""

from __future__ import annotations

import re

LINES_PER_BOX = 2  # lines per text box (dialogue)

# Default max Hanzi per line (module ``word_count`` may override).
DEFAULT_WORD_COUNT = 14

# Match hook CHS metrics (FONT_12PX_DRAW / CHS_GLYPH_ADVANCE_PX).
CHS_ADVANCE_PX = 12
CHS_CELL_PX = 16  # last glyph needs full cell; cursor only advances 12


def chs_line_width_px(word_count: int) -> int:
    """Pixel width needed for ``word_count`` Hanzi (12px step, 16px last cell)."""
    n = max(1, int(word_count))
    return (n - 1) * CHS_ADVANCE_PX + CHS_CELL_PX


def chs_word_count_for_width_px(width_px: int) -> int:
    """Inverse of :func:`chs_line_width_px` — max Hanzi in ``width_px``."""
    w = max(int(width_px), CHS_CELL_PX)
    return max(1, (w - CHS_CELL_PX) // CHS_ADVANCE_PX + 1)


# Player/rival name vars: ~6 halfwidth slots → count as 6 units
_VAR_UNITS = {"player": 6, "rival": 6}
_DEFAULT_VAR_UNITS = 8

# HMA color/style bracket codes (zero display width)
_COLOR_NAMES = {
    "white", "white2", "white3", "black",
    "grey", "gray", "darkgrey", "darkgray", "lightgrey", "lightgray",
    "red", "orange", "green", "lightgreen",
    "blue", "lightblue", "lightblue2", "lightblue3",
    "cyan", "navyblue", "darknavyblue",
    "transp", "yellow", "magenta", "skyblue", "darkskyblue", "black2",
}

# CJK punctuation that must not start a line
_NO_BREAK_BEFORE = set("。，！？、）」』】〉》：；…～”’")

# CJK punctuation that must not end a line (next char must stay with it)
_NO_BREAK_AFTER = set("（「『【〈《“‘")

# Common compound words that should not be split across lines
# (still count as len(chars) toward word_count — never as 1).
_COMPOUNDS = [
    "宝可梦", "红白机", "精灵球", "训练师", "道馆主", "冠军联盟",
    "大木博士", "小智", "小茂", "火箭队", "四天王",
    "妙蛙种子", "小火龙", "杰尼龟", "皮卡丘",
]

# Tokenizer: control codes, variables, compound words, ASCII words, or single chars
_TOKEN_RE = re.compile(
    r"\\btn[0-9A-Fa-f]{2}"
    r"|\\CC[0-9A-Fa-f]{4}"
    r"|\\B[0-9A-Fa-f]"
    r"|\\\?[0-9A-Fa-f]{2}"
    r"|\\[plnr]"
    r"|\[[a-zA-Z_]\w*\]"
    r"|" + "|".join(re.escape(w) for w in sorted(_COMPOUNDS, key=len, reverse=True))
    + r"|[A-Za-z0-9]+"
    r"|.",
    re.DOTALL,
)

# Hard line-break markers (literal backslash codes or real newlines)
_HARD_BREAK_RE = re.compile(r"\\n|\n")


def wrap_text(
    text: str,
    word_count: int | None = None,
    lines_per_box: int = LINES_PER_BOX,
    target_lang: str = "zh-Hans",
    *,
    wrap_pages: bool = True,
    max_lines: int | None = None,
) -> str:
    """Wrap translated text to fit GBA text boxes.

    ``word_count``：每行最大汉字数（缺省 14）；中文直接按全角单位计。
    ``wrap_pages`` / ``max_lines``：对话翻页与说明窗截断。

    ★ 2026-12-20：保留译文已有的显式布局：
      - ``\\n`` / 换行 = 同页换行；``\\l`` 归一为页界并用「重复上一行」
        模拟原版卷行版式（当前引擎把 \\l 编成 0xFB 清窗翻页）；
      - 只对超宽行自动折行；两个可见行满 ``lines_per_box`` 才补 ``\\p``；
      - 旧实现把 ``\\l`` 当 0 宽、按 13 字预算重排整段，会把
        「可靠」「世界」「等待」等词拆跨行/跨页（开场 f12–f14/f34/f36）。
    """
    if not text:
        return text

    if word_count is None:
        word_count = DEFAULT_WORD_COUNT
    word_count = max(1, int(word_count))

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 当前中文文本引擎把 \\l 编码为 0xFB（等待+清窗；原版 0xFA 卷行在自研
    # 渲染下错位/右缘残字，实测不可用）。\\l 由 _wrap_paragraph 作为段内页界
    # 处理，并用「重复上一行」模拟卷行，不再作为 0 宽 token 混进自动折行
    # （开场「可靠/这个/世界/等待」被拆的根因之一）。

    # ZH: do not keep a blank line before paragraph-wait (\\n then \\p → FE+FB).
    # That parks the wait arrow on an empty line; put \\p on the same line as
    # the last glyph (``text{\\p}more`` / ``text\\pmore``).
    if str(target_lang).startswith("zh"):
        text = re.sub(r"(?:\\n|\n)+(\{\\p\})", r"\1", text)
        text = re.sub(r"(?:\\n|\n)+(\\p)(?![a-zA-Z])", r"\1", text)

    if not wrap_pages:
        return _wrap_lines_only(text, word_count, max_lines or lines_per_box)

    _PARA = "\x00PARA\x00"
    text = text.replace("\\.", _PARA)
    text = text.replace("\\p", _PARA)
    text = text.replace("\\n\\n", _PARA)
    text = text.replace("\n\n", _PARA)

    paragraphs = text.split(_PARA)
    # Trailing \n\n / \p is a wait (AXVJ 0xFB), not an empty page to drop.
    # Example: wild encounter 「…！\n\n」 → JP ab FB FF; skipping it auto-advances battle.
    trailing_wait = (
        len(paragraphs) > 1
        and not (paragraphs[-1].strip() or "\\l" in paragraphs[-1])
    )

    wrapped_paras: list[str] = []
    for para in paragraphs:
        if not para.strip() and "\\l" not in para:
            continue
        wrapped = _wrap_paragraph(para, word_count, lines_per_box)
        if wrapped:
            wrapped_paras.append(wrapped)

    out = "\\p".join(wrapped_paras)
    if trailing_wait:
        out = f"{out}\\p" if out else "\\p"
    return out


def _wrap_paragraph(para: str, word_count: int, lines_per_box: int) -> str:
    """Wrap one paragraph, preserving explicit ``\\n`` and ``\\l`` line layout.

    The paragraph is split into content pieces + separators (``\\\\l`` or
    ``\\\\n``/real newline). Each piece is auto-wrapped only if wider than
    ``word_count``. Rebuild:
      - ``\\l`` stays at end of its line; next line follows directly (the game
        scrolls one line on 0xFA), and resets the visible line counter;
      - another line after ``lines_per_box`` visible lines becomes ``\\p``.
    """
    parts = re.split(r"(\\l|\\n|\n)", para)
    lines: list[str] = []
    seps: list[str] = []
    for i in range(0, len(parts), 2):
        content = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        sep_out = "\\n" if sep and sep != "\\l" else sep
        if content.strip():
            wrapped_lines = _wrap_to_lines(content, word_count)
        elif content:
            wrapped_lines = [content]
        else:
            wrapped_lines = []
        if not wrapped_lines:
            continue
        for j, ln in enumerate(wrapped_lines):
            lines.append(ln)
            seps.append("\\n" if j < len(wrapped_lines) - 1 else sep_out)

    # 当前引擎把 \\l 编成 0xFB（清窗翻页），无法做原版 0xFA 卷行；这里用
    # **重复上一行** 模拟卷行版式：页1 [L1,L2] \\l L3 → 页2 [L2,L3]，
    # 与原版/美版/第三方画面一致（开场「有时是亲密的玩伴，\n有时是可靠的搭档。」
    # 「我一直投身于研究之中。\n这就是我身为博士的使命。」等）。
    pages: list[list[str]] = []
    cur: list[str] = []
    carry_pending = False
    for k, ln in enumerate(lines):
        if carry_pending:
            carry_pending = False
        elif len(cur) >= lines_per_box:
            pages.append(cur)
            cur = []
        cur.append(ln)
        if seps[k] == "\\l":
            pages.append(cur)
            cur = [ln]          # 卷行后上一行保留为新页第 1 行
            carry_pending = True
    if cur and not carry_pending:
        pages.append(cur)
    out: list[str] = []
    for pi, pg in enumerate(pages):
        if pi > 0:
            out.append("\\p")
        out.append("\\n".join(pg))
    return "".join(out)


# 日版单字节字形（PCS 原版 8px 推进；不是 CHS F7 的 12px 槽）。
# ，、； 走 F7 12px，不在本集合内。
_JP_8PX_PUNCT = set("。！？：…‥～ー・「」『』“”‘’／")


def _char_width_px(ch: str) -> int:
    """Display advance of one char: ASCII / 日版单字节标点 8px，其余全角 12px。"""
    if ord(ch) < 128 or ch in _JP_8PX_PUNCT:
        return 8
    return CHS_ADVANCE_PX


def _token_width_px(tok: str) -> int:
    if tok.startswith("\\"):
        return 0
    if tok.startswith("[") and tok.endswith("]"):
        name = tok[1:-1].lower()
        if name in _COLOR_NAMES:
            return 0
        return _VAR_UNITS.get(name, _DEFAULT_VAR_UNITS) * CHS_ADVANCE_PX
    return sum(_char_width_px(ch) for ch in tok)


def _desc_tokens(text: str) -> list[str]:
    """说明模块按字符级切分：拆开 _COMPOUNDS，ASCII 连串（数字/HP）保持整 token。"""
    out: list[str] = []
    compound_set = set(_COMPOUNDS)
    for tok in _TOKEN_RE.findall(text):
        if tok in compound_set:
            out.extend(list(tok))
        else:
            out.append(tok)
    return out


def _line_width_px(line: str) -> int:
    return sum(_token_width_px(t) for t in _desc_tokens(line))


def _wrap_to_lines_px(text: str, budget_px: int) -> list[str]:
    """说明框折行：按真实字形像素宽度 + 字符级折行（不保护复合词）。"""
    tokens = _desc_tokens(text)
    if not tokens:
        return [text] if text else []

    lines: list[list[str]] = []
    cur: list[str] = []
    cur_w = 0
    for i, tok in enumerate(tokens):
        w = _token_width_px(tok)
        if w > 0 and cur_w > 0 and cur_w + w > budget_px:
            if _can_break_before(tokens, i):
                lines.append(cur)
                cur = [tok]
                cur_w = w
            elif cur:
                # 避头点：把上一字连同标点移到下一行
                prev = cur.pop()
                if cur:
                    lines.append(cur)
                cur = [prev, tok]
                cur_w = _token_width_px(prev) + w
            else:
                cur.append(tok)
                cur_w += w
        else:
            cur.append(tok)
            cur_w += w
    if cur:
        lines.append(cur)
    return ["".join(line) for line in lines if line]


def _desc_layout_score(lines: list[str], budget_px: int) -> tuple:
    """说明框版式评分：行数少 > 行尾空隙小 > 末行至少 2 字 > 末行更满。"""
    if not lines:
        return (0, 0, 0, 1, 0)
    widths = [_line_width_px(ln) for ln in lines]
    gaps = [budget_px - w for w in widths[:-1]]
    max_gap = max(gaps) if gaps else 0
    last_len = len([c for c in lines[-1] if ord(c) >= 128 or c.isalnum()])
    return (len(lines), max_gap >= 12, max_gap, 0 if last_len >= 2 else 1, -widths[-1])


def _wrap_lines_only(text: str, word_count: int, max_lines: int) -> str:
    """Shop/desc: strip seed ``\\n``/``\\p``, 按真实像素宽度字符级重排，无 ``\\p``。

    预算 = ``word_count × 12px``（道具说明 8→96px、招式说明 12→144px、
    图鉴说明 16→192px）；ASCII 数字/字母与日版单字节标点 ``。`` 等为 8px，
    汉字与 F7 的 ``，`` 为 12px。句末 ``。`` 若导致额外行/行尾空隙，
    尝试去掉后比较版式（原版日文说明本就不带句号）。
    """
    flat = (
        text.replace("\\.", "")
        .replace("\\p", "")
        .replace("\\n", "")
        .replace("\n", "")
    )
    if not flat:
        return ""
    budget_px = max(1, int(word_count)) * CHS_ADVANCE_PX
    all_lines = _wrap_to_lines_px(flat, budget_px)
    if flat.endswith("。") and flat[:-1].strip():
        alt = _wrap_to_lines_px(flat[:-1], budget_px)
        if _desc_layout_score(alt, budget_px) < _desc_layout_score(all_lines, budget_px):
            all_lines = alt
    if max_lines is not None and max_lines > 0:
        all_lines = all_lines[: max(1, int(max_lines))]
    return _distribute_lines(all_lines, lines_per_box=10**9, wrap_pages=False)


def _segment_and_wrap(text: str, word_count: int) -> list[str]:
    """Split on hard ``\\n`` / real newlines, wrap each segment at word_count."""
    parts = _HARD_BREAK_RE.split(text)
    all_lines: list[str] = []
    for seg in parts:
        if not seg.strip() and "\\l" not in seg:
            continue
        seg = seg.replace("\\n", "")
        if not seg.strip() and "\\l" not in seg:
            continue
        all_lines.extend(_wrap_to_lines(seg, word_count))
    return all_lines


def _token_units(token: str) -> int:
    """How many ``word_count`` slots a token consumes (汉字个数)."""
    if token.startswith("\\btn"):
        return 2
    if token.startswith("\\"):
        return 0
    if token.startswith("[") and token.endswith("]"):
        name = token[1:-1].lower()
        if name in _COLOR_NAMES:
            return 0
        return _VAR_UNITS.get(name, _DEFAULT_VAR_UNITS)
    cjk = 0
    narrow = 0
    for ch in token:
        if _is_cjk(ch):
            cjk += 1
        else:
            narrow += 1
    return cjk + ((narrow + 1) // 2 if narrow else 0)


def _is_cjk(ch: str) -> bool:
    """CJK / fullwidth — one word_count unit."""
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3400 <= cp <= 0x4DBF
        or 0x3000 <= cp <= 0x303F
        or 0xFF01 <= cp <= 0xFF60
        or 0xFE30 <= cp <= 0xFE4F
    )


def _can_break_before(tokens: list[str], idx: int) -> bool:
    """Check whether we may insert a line break before tokens[idx]."""
    tok = tokens[idx]
    if tok in _NO_BREAK_BEFORE:
        return False
    if idx > 0 and tokens[idx - 1] in _NO_BREAK_AFTER:
        return False
    return True


def _wrap_to_lines(text: str, word_count: int) -> list[str]:
    """Wrap by Hanzi count; ``word_count`` = max 汉字 per line (already CHS-adjusted)."""
    tokens = _TOKEN_RE.findall(text)
    if not tokens:
        return [text] if text else []

    budget = max(1, int(word_count))
    lines: list[list[str]] = [[]]
    line_units = 0

    def _units_of(seq: list[str]) -> int:
        return sum(_token_units(t) for t in seq)

    for i, tok in enumerate(tokens):
        w = _token_units(tok)

        if w > 0 and line_units > 0 and line_units + w > budget:
            if _can_break_before(tokens, i):
                lines.append([])
                line_units = 0
            elif lines[-1]:
                # 「字。」不可在句号前断 → 末字+句号一起到下一行
                prev = lines[-1].pop()
                line_units = _units_of(lines[-1])
                lines.append([prev])
                line_units = _token_units(prev)

        lines[-1].append(tok)
        line_units += w

    return ["".join(line) for line in lines if line]


def _distribute_lines(
    lines: list[str],
    lines_per_box: int,
    *,
    wrap_pages: bool = True,
) -> str:
    """Join lines with ``\\n``; optionally ``\\p`` every ``lines_per_box``."""
    if not lines:
        return ""

    parts: list[str] = []
    line_in_box = 0

    for i, line in enumerate(lines):
        if i > 0:
            if wrap_pages and line_in_box >= lines_per_box:
                parts.append("\\p")
                line_in_box = 0
            else:
                parts.append("\\n")
        parts.append(line)
        line_in_box += 1

    return "".join(parts)
