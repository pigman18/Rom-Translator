/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档100: tm3 背景色必须与 tm0/tm2 一样取运行时 `WIN_COLOR_D`；tm1 仍用 `tpl[6]`（保留 BUG-4 处理），否则初始宠标签白底白字。
 * 文档102: `grid_space_tm1` 在 `phase != 0` 时空白表项只写下一列并前移 cursor X，保留前字共享列；phase=0 仍写当前列空白表项（与 `grid_space_tm2` 同构）。
 * 文档119: `GetStringWidthColumns`：F7 汉字计 12px 跳 4B、PCS/ASCII 8px、FC 按 `fc_arg_count` 跳过、`FD 01` 玩家名取 `0x02024C04` 长度×8px、其它 FA..FF 跳过、FE/FB 取最宽行，返回 `ceil(px/8)` 列数。
 */
/* =====================================================================================
 * text_draw.c — 4bpp 合成、tile 落址、绘制入口
 *
 * 从 PrintNextChar_hook.c 原样搬出，零行为变化：
 *   §1 基础常量
 *   §2 目标格：一次打印的落址参数
 *   §3 4bpp 读写原语（GBA VRAM 禁止 byte 写，一律 32bit）
 *   §4 tile 落址
 *   §5 颜色与字库
 *   §6 流宽度（导出给 MapNamePopup 等复用）
 *   §7 一行 8px 像素列的读取（按 mode 拆成 4 个落址原语）
 *   §9 发射：把 p0/p1 写入 VRAM/缓冲（按 mode 拆成 4 个落址原语）
 *   §10 两个绘制核心（合成像素）+ 空格/跳过原语
 *   §11 每个 textMode 的入口（主文件 sPrintGlyphFuncs[textMode] 指向）
 * ===================================================================================== */
#include "game.h"
#include "text_grid.h"
#include "text_tile.h"
#include "text_control.h"
#include "text_draw.h"

/* =====================================================================
 * §1 基础常量
 * ===================================================================== */
#define TPL_TILE_DATA    0x0C
#define TPL_TILEMAP      0x10

/* =====================================================================
 * §2 目标格：一次打印的落址参数
 * ===================================================================== */
static int grid_is_buffered(TextPrinter *win)
{
    const uint8_t *tpl = win_template(win);

    return (win_u8(win, WIN_TEXTMODE) == 2u)
        || (tpl != 0 && win_u32(tpl, TPL_TILEMAP) == 0u);
}

int grid_is_tm3(TextPrinter *win)
{
    return win_u8(win, WIN_TEXTMODE) == 3u && !grid_is_buffered(win);
}

static int grid_is_tm1(TextPrinter *win)
{
    return win_u8(win, WIN_TEXTMODE) == 1u && !grid_is_buffered(win);
}

/* FC 14 缩短半角(PCS)步进；中文 12px 不变。tm3 像素游标与 tm1
 * 屏幕格网格（共享列合成）都支持自定义步进；其余 mode 保持原
 * 8px 语义。0/超界回退 8px。 */
unsigned grid_pcs_advance(TextPrinter *win)
{
    unsigned sp;

    if (!grid_is_tm3(win) && !grid_is_tm1(win))
        return CHS_GLYPH_ADVANCE_JP_PX;
    sp = (unsigned)win_u8(win, WIN_PCS_SPACING);
    if (sp == 0u || sp > CHS_GLYPH_ADVANCE_JP_PX)
        return CHS_GLYPH_ADVANCE_JP_PX;
    return sp;
}

static int grid_setup(TextPrinter *win, GridTarget *t, unsigned phase)
{
    const uint8_t *tpl = win_template(win);

    t->cx  = win_u8(win, WIN_CURSOR_X);
    t->rel = win_u8(win, WIN_CURSOR_TILE_X);
    t->buffered = grid_is_buffered(win);
    /* tm0/tm1 不变量：CURSOR_TILE_X / TILE_OFFSET 指向下一个空闲列（ceil 宽度）。
     * 当前字起点可能是上一字占用的共享列，phase!=0 时回退一列。
     * tm1 同步该不变量，避免 \p/FA 下箭头把末字右半共享列覆盖成半字。 */
    if (!t->buffered && phase != 0u && t->rel != 0u) {
        unsigned tm = win_u8(win, WIN_TEXTMODE);

        if (tm == 0u || tm == 1u)
            t->rel--;
    }
    t->col = t->cx + t->rel;
    t->base = t->buffered ? win_u32(win, WIN_TILE_DATA)
                          : (tpl ? *(const uint32_t *)(const void *)(tpl + TPL_TILE_DATA) : 0u);
    return t->base != 0u && t->col < GRID_COLS_PER_SEG;
}

/* =====================================================================
 * §3 4bpp 读写原语（GBA VRAM 禁止 byte 写，一律 32bit）
 * ===================================================================== */
static void grid_pair_load(uint8_t *p, uint32_t addr)
{
    uint32_t *d = (uint32_t *)(void *)p;
    const uint32_t *s = (const uint32_t *)(const void *)(uintptr_t)addr;
    unsigned i;

    for (i = 0u; i < GRID_PAIR_BYTES / 4u; ++i)
        d[i] = s[i];
}

static void grid_pair_store(const uint8_t *p, uint32_t addr)
{
    uint32_t *d = (uint32_t *)(void *)(uintptr_t)addr;
    const uint32_t *s = (const uint32_t *)(const void *)p;
    unsigned i;

    for (i = 0u; i < GRID_PAIR_BYTES / 4u; ++i)
        d[i] = s[i];
}

/* tm3：上半片在 tile t，下半片在 t+30，不是连续 64B */
static void grid_half_load(uint8_t *p, uint32_t addr)
{
    uint32_t *d = (uint32_t *)(void *)p;
    const uint32_t *s = (const uint32_t *)(const void *)(uintptr_t)addr;
    unsigned i;

    for (i = 0u; i < GRID_PAIR_BYTES / 8u; ++i)
        d[i] = s[i];
}

static void grid_half_store(const uint8_t *p, uint32_t addr)
{
    uint32_t *d = (uint32_t *)(void *)(uintptr_t)addr;
    const uint32_t *s = (const uint32_t *)(const void *)p;
    unsigned i;

    for (i = 0u; i < GRID_PAIR_BYTES / 8u; ++i)
        d[i] = s[i];
}

static void grid_tm3_load_col(uint8_t *p, uint32_t base, uint16_t t)
{
    grid_half_load(p, base + 32u * (uint32_t)t);
    grid_half_load(p + GRID_PAIR_BYTES / 2u,
                   base + 32u * (uint32_t)(t + GRID_TM3_ROW_STRIDE));
}

static void grid_tm3_store_col(const uint8_t *p, uint32_t base, uint16_t t)
{
    grid_half_store(p, base + 32u * (uint32_t)t);
    grid_half_store(p + GRID_PAIR_BYTES / 2u,
                    base + 32u * (uint32_t)(t + GRID_TM3_ROW_STRIDE));
}

/* 4bpp 低半字节 = 左像素 */
static uint8_t grid_pair_px(const uint8_t *p, unsigned x, unsigned y)
{
    unsigned off = ((y >= 8u) ? 32u : 0u) + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = p[off];

    return (x & 1u) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0xFu);
}

static void grid_pair_set(uint8_t *p, unsigned x, unsigned y, uint8_t v)
{
    unsigned off = ((y >= 8u) ? 32u : 0u) + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = p[off];

    if (x & 1u)
        p[off] = (uint8_t)((b & 0x0Fu) | (uint8_t)(v << 4));
    else
        p[off] = (uint8_t)((b & 0xF0u) | (uint8_t)(v & 0xFu));
}

/* 字库 128B = TL(0) BL(32) TR(64) BR(96)，16×16 槽 */
static uint8_t grid_glyph_px(const uint8_t *g, unsigned x, unsigned y)
{
    unsigned tile = (x >> 3) * 2u + (y >> 3);
    unsigned off = tile * 32u + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = g[off];

    return (x & 1u) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0xFu);
}

static void grid_copy32(uint8_t *dst, const uint8_t *src)
{
    uint32_t *d = (uint32_t *)(void *)dst;
    const uint32_t *s = (const uint32_t *)(const void *)src;
    unsigned i;

    for (i = 0u; i < 8u; ++i)
        d[i] = s[i];
}

static void grid_pair_fill(uint8_t *p, uint8_t bg)
{
    uint32_t *d = (uint32_t *)(void *)p;
    uint32_t v = (uint32_t)bg * 0x11111111u;
    unsigned i;

    for (i = 0u; i < GRID_PAIR_BYTES / 4u; ++i)
        d[i] = v;
}

/* =====================================================================
 * §4 tile 落址
 * ===================================================================== */
static unsigned grid_cursor_ty(TextPrinter *win)
{
    return (unsigned)win_u8(win, WIN_CURSOR_Y)
         + (unsigned)win_u8(win, WIN_CURSOR_TILE_Y);
}

static uint16_t grid_tilemap_entry(const uint16_t *map, unsigned x, unsigned y)
{
    return (uint16_t)(map[y * GRID_TILEMAP_W + x] & 0x3FFu);
}

/* tm0 直写：tile = TILE_BASE + TILE_OFFSET */
static uint16_t grid_tile_linear(TextPrinter *win)
{
    return (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE)
                    + (unsigned)win_u16(win, WIN_TILE_OFFSET));
}

/* tm3 线性：tile = TB + 2 + (curX + wpx>>3) + 30*(curY+curTY) */
static uint16_t grid_tile_tm3(TextPrinter *win, unsigned wpx)
{
    unsigned x = (unsigned)win_u8(win, WIN_CURSOR_X) + (wpx >> 3);
    unsigned y = grid_cursor_ty(win);

    return (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + 2u
                    + x + GRID_TM3_ROW_STRIDE * y);
}

/* tm3 像素游标存 WIN_TILE_OFFSET（tm3 原版不读该字段） */
unsigned grid_tm3_wpx(const TextPrinter *win)
{
    return win_u16(win, WIN_TILE_OFFSET);
}

void grid_tm3_wpx_set(TextPrinter *win, unsigned px)
{
    win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)px);
}

/* =====================================================================
 * §5 颜色与字库
 * ===================================================================== */
static uint8_t grid_fg(TextPrinter *win)
{
    return win_u8(win, WIN_COLOR_C);
}

static uint8_t grid_shadow(TextPrinter *win)
{
    return win_u8(win, WIN_COLOR_E);
}

static uint8_t grid_bg(TextPrinter *win)
{
    const uint8_t *tpl = win_template(win);

    if (win_u8(win, WIN_TEXTMODE) == 0u)
        return win_u8(win, WIN_COLOR_D);
    if (win_u8(win, WIN_TEXTMODE) == 2u)
        return win_u8(win, WIN_COLOR_D);
    /* tm3：原版 tm3 绘制器（0x08003520）每字都读运行时 win[0x0D] 作背景色，
     * 字符串里的 FC 04 可把背景改透明（初始宠 label：0F/00/08 -> 白字透明底）。
     * 用 tpl[6]=15 会把整块字模底涂成白色方块。 */
    if (win_u8(win, WIN_TEXTMODE) == 3u)
        return win_u8(win, WIN_COLOR_D);
    if (tpl)
        return tpl[6];
    return win_u8(win, WIN_COLOR_D);
}

void grid_font_select(uint8_t font_num, GridFontSel *s)
{
    if (font_num == 2u || font_num == 4u) {
        s->data = (const uint8_t *)(uintptr_t)ADDR_FONT_CHS_SMALL;
        s->advance = CHS_GLYPH_ADVANCE_SMALL;
        s->ink_w = CHS_INK_SMALL_W;
        s->ink_h = CHS_INK_SMALL_H;
        s->pad = CHS_INK_SMALL_TOP;
    } else {
        s->data = (const uint8_t *)(uintptr_t)GRID_FONT_NORMAL;
        s->advance = CHS_GLYPH_ADVANCE_PX;
        s->ink_w = GRID_INK_W;
        s->ink_h = CHS_INK_NORMAL_H;
        s->pad = CHS_INK_NORMAL_TOP;
    }
    s->dual = (s->data == (const uint8_t *)(uintptr_t)ADDR_FONT_CHS_SMALL)
           || (s->data == (const uint8_t *)(uintptr_t)ADDR_FONT_CHS_NORMAL);
}

/* =====================================================================
 * §6 流宽度（导出给 MapNamePopup 等复用）
 * ===================================================================== */
uint32_t GetStringWidth(const uint8_t *buf, uint32_t max_bytes)
{
    uint32_t w = 0u;
    uint32_t i = 0u;

    if (!buf)
        return 0u;
    while (i < max_bytes) {
        uint8_t c = buf[i];

        if (c == 0xFFu)
            break;
        if (c == 0xFEu || c == 0xFBu) {
            w = 0u;
            ++i;
            continue;
        }
        if (c == 0xFCu) {
            uint8_t t = (i + 1u < max_bytes) ? buf[i + 1u] : 0u;

            i += 2u + fc_arg_count(t);
            continue;
        }
        if (c == 0xF7u && i + 1u < max_bytes && buf[i + 1u] == 0u) {
            w += CHS_GLYPH_ADVANCE_PX;
            i += 4u;
            continue;
        }
        if (c >= PCS_CTRL_BASE) {
            ++i;
            continue;
        }
        w += CHS_GLYPH_ADVANCE_JP_PX;
        ++i;
    }
    return w;
}

/* 菜单宽度测量（原版 0x080B0790 的替换实现）：按可见像素宽换算 8px tile 列。
 * 原版逐字节计数（每个 F7 4B token 会被算成 4 列）；这里 F7 汉字算 12px、
 * PCS/ASCII 算 8px、控制码跳过、FD 01 按玩家名长度计；多行取最宽行，
 * 最后 ceil(px/8) 返回列数（与原函数返回值单位一致）。 */
uint16_t GetStringWidthColumns(const uint8_t *buf)
{
    uint32_t cur = 0u;
    uint32_t best = 0u;
    uint32_t i = 0u;

    if (!buf)
        return 0u;
    while (i < 0x10000u) {
        uint8_t c = buf[i];

        if (c == 0xFFu)
            break;
        if (c == 0xFEu || c == 0xFBu) {
            if (cur > best)
                best = cur;
            cur = 0u;
            ++i;
            continue;
        }
        if (c == 0xFCu) {
            uint8_t t = buf[i + 1u];

            i += 2u + fc_arg_count(t);
            continue;
        }
        if (c == 0xFDu) {
            if (buf[i + 1u] == 1u) {
                const uint8_t *name =
                    (const uint8_t *)(uintptr_t)0x02024C04u;
                uint32_t n = ((uint32_t (*)(const uint8_t *))
                              (ADDR_STRING_LENGTH | 1u))(name);

                cur += n * CHS_GLYPH_ADVANCE_JP_PX;
                i += 2u;
                continue;
            }
            ++i;
            continue;
        }
        if (c == 0xF7u && buf[i + 1u] == 0u) {
            cur += CHS_GLYPH_ADVANCE_PX;
            i += 4u;
            continue;
        }
        if (c >= PCS_CTRL_BASE) {
            ++i;
            continue;
        }
        cur += CHS_GLYPH_ADVANCE_JP_PX;
        ++i;
    }
    if (cur > best)
        best = cur;
    return (uint16_t)((best + 7u) >> 3);
}

/* =====================================================================
 * §7 一行 8px 像素列的读取（含挑回上一字右缘）
 *    原 grid_load 按 textMode 分支，现拆成 4 个落址原语，由 §10 的
 *    PrintGlyph_TextModeN 选择（主文件按 textMode 分派）。
 * ===================================================================== */
static void grid_load_fill(uint8_t *p0, uint8_t *p1, uint8_t bg)
{
    grid_pair_fill(p0, bg);
    grid_pair_fill(p1, bg);
}

static void grid_load_blend(uint8_t *p0, const uint8_t *q,
                            unsigned phase, uint8_t bg)
{
    unsigned x, y;

    for (y = 0u; y < 16u; ++y) {
        for (x = 0u; x < phase && x < 8u; ++x) {
            uint8_t v = grid_pair_px(q, x, y);

            if (v != 0u && v != bg)
                grid_pair_set(p0, x, y, v);
        }
    }
}

/* tm0 / tm1：屏幕 tilemap 落址。linear=1 → tm0 线性（TB+TO）；0 → tm1 网格。 */
static void grid_load_screen(TextPrinter *win, GridTarget *t,
                             uint8_t *p0, uint8_t *p1,
                             unsigned ncols, unsigned phase, uint8_t bg,
                             unsigned wpx, int linear)
{
    uint32_t tmp[GRID_PAIR_BYTES / 4u];
    uint8_t *q = (uint8_t *)(void *)tmp;
    const uint8_t *tpl;
    const uint16_t *map;
    uint16_t t0;
    unsigned ty, hi;

    (void)wpx;
    grid_load_fill(p0, p1, bg);
    if (phase == 0u)
        return;

    tpl = win_template(win);
    if (linear) {
        /* tm0：TILE_OFFSET 是下一空闲列；当前字起点在 phase!=0 时回退一列。 */
        uint16_t to = win_u16(win, WIN_TILE_OFFSET);

        if (to >= 2u)
            to = (uint16_t)(to - 2u);
        t0 = (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + to);
    } else {
        t0 = TextTile_Resolve(win, t->col, ncols);
    }
    ty = grid_cursor_ty(win);
    /* 注入式落址期间 tile 号可超过 GRID_TILE_LIMIT（专属池由界面 hook 指定）；
     * 其余情况维持 0x1F0 上限。linear(tm0) 一直是 10 位上限。 */
    hi = (linear || (!linear && TextTile_InjectActive())) ? GRID_TILE_BITS
                                                          : GRID_TILE_LIMIT;

    if (tpl && !linear) {
        map = (const uint16_t *)(const void *)(uintptr_t)win_u32(tpl, TPL_TILEMAP);
        if (map && t->col < GRID_TILEMAP_W && ty < GRID_TILEMAP_W) {
            unsigned v = grid_tilemap_entry(map, t->col, ty);

            if (v != 0u && v < hi)
                t0 = (uint16_t)v;
        }
    }
    if ((unsigned)t0 + 2u * (ncols - 1u) + 2u > hi)
        return;
    grid_pair_load(q, t->base + 32u * t0);
    grid_load_blend(p0, q, phase, bg);
}

static void grid_load_tm0(TextPrinter *win, GridTarget *t,
                          uint8_t *p0, uint8_t *p1,
                          unsigned ncols, unsigned phase, uint8_t bg,
                          unsigned wpx)
{
    grid_load_screen(win, t, p0, p1, ncols, phase, bg, wpx, 1);
}

static void grid_load_tm1(TextPrinter *win, GridTarget *t,
                          uint8_t *p0, uint8_t *p1,
                          unsigned ncols, unsigned phase, uint8_t bg,
                          unsigned wpx)
{
    grid_load_screen(win, t, p0, p1, ncols, phase, bg, wpx, 0);
}

/* tm3：像素游标 + 30 tile 行距，上下半片不连续。 */
static void grid_load_tm3(TextPrinter *win, GridTarget *t,
                          uint8_t *p0, uint8_t *p1,
                          unsigned ncols, unsigned phase, uint8_t bg,
                          unsigned wpx)
{
    uint32_t tmp[GRID_PAIR_BYTES / 4u];
    uint8_t *q = (uint8_t *)(void *)tmp;
    uint16_t t3;
    unsigned extra;

    grid_load_fill(p0, p1, bg);
    if (phase == 0u)
        return;

    t3 = grid_tile_tm3(win, wpx);
    extra = (ncols > 1u) ? 1u : 0u;
    if ((unsigned)t3 + GRID_TM3_ROW_STRIDE + extra >= GRID_TM3_TILE_LIMIT)
        return;
    grid_tm3_load_col(q, t->base, t3);
    grid_load_blend(p0, q, phase, bg);
}

/* tm2 / 模板 tilemap=NULL：从 win[0x20] 缓冲直读。 */
static void grid_load_tm2(TextPrinter *win, GridTarget *t,
                          uint8_t *p0, uint8_t *p1,
                          unsigned ncols, unsigned phase, uint8_t bg,
                          unsigned wpx)
{
    uint32_t tmp[GRID_PAIR_BYTES / 4u];
    uint8_t *q = (uint8_t *)(void *)tmp;
    uint32_t addr;

    (void)t;
    (void)ncols;
    (void)wpx;
    grid_load_fill(p0, p1, bg);
    if (phase == 0u)
        return;

    addr = win_u32(win, WIN_TILE_DATA);
    grid_pair_load(q, addr);
    grid_load_blend(p0, q, phase, bg);
}

/* =====================================================================
 * §9 发射：把 p0/p1 写入 VRAM/缓冲，并按落址 mode 推进游标
 *    原 grid_emit 按 textMode 分支，现拆成 4 个 mode 原语（tm0/tm1/tm2/tm3）。
 * ===================================================================== */
/* tm0：线性分配，不变量 CURSOR_TILE_X/TILE_OFFSET 指向下一个空闲列。
 * 本字起点 = 不变量回退 (phase?1:0) 列；本字占用 ncols 列，按 ncols 推进
 * 到下一空闲列（不是按像素 phase 的 delta）。这样换行/下箭头/后续行天然
 * 从末字右侧的空闲列开始，共享列由前后两字逐像素合成。 */
static void grid_emit_tm0(TextPrinter *win, GridTarget *t,
                          const uint8_t *p0, const uint8_t *p1,
                          unsigned ncols, unsigned delta, unsigned phase,
                          unsigned width_px, unsigned adv_px)
{
    uint16_t to = win_u16(win, WIN_TILE_OFFSET);
    unsigned base_rel = t->rel;
    uint16_t lt;
    unsigned c, next_rel;

    (void)delta;
    (void)width_px;
    (void)adv_px;
    if (phase != 0u && to >= 2u)
        to = (uint16_t)(to - 2u);
    lt = (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + to);
    next_rel = base_rel + ncols;
    if ((unsigned)lt + 2u * ncols > GRID_TILE_BITS) {
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)next_rel);
        win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(to + 2u * ncols));
        return;
    }
    grid_pair_store(p0, t->base + 32u * lt);
    if (ncols > 1u)
        grid_pair_store(p1, t->base + 32u * (lt + 2u));
    for (c = 0u; c < ncols; ++c) {
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(base_rel + c));
        UpdateTilemap_PreserveCursorX(win,
            (uint16_t)(lt + 2u * c), (uint16_t)(lt + 2u * c + 1u));
    }
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)next_rel);
    win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(to + 2u * ncols));
}

/* tm1：注入式走旧 Resolve；其余按屏幕格 (win, col, ty) 持久分配 tile pair。
 * ARCH: 根因=旧 tm1 把屏幕行折叠成 band=(row&7) 固定 31 列池，多个窗口同 band 并发
 * （商店帧 021 钱包+对话框第二行+背包第 8 行 8+13+14>31 列）时翻列槽冲突，grid_tile_find_free
 * 失败后回退 t0 覆盖钱包 0x37/0x3b；已修根因=TextTile_Cell 按屏幕格持久分配独立 pair 并存
 * EWRAM 槽表，避开所有启用 BG tilemap 引用槽。
 * ARCH: 根因=tm1 游标按 delta 停在末字右半共享列，0xFB/0xFA DrawInitialDownArrow 按
 * CURSOR_TILE_X 写箭头覆盖末字右半（句末半字）；已修根因=tm1 游标统一为「下一空闲列」，
 * phase!=0 回退共享列起画，写完后推进 rel+ncols。 */
static void grid_emit_tm1(TextPrinter *win, GridTarget *t,
                          const uint8_t *p0, const uint8_t *p1,
                          unsigned ncols, unsigned delta, unsigned phase,
                          unsigned width_px, unsigned adv_px)
{
    unsigned c;
    unsigned ty;

    (void)phase;
    (void)width_px;
    (void)adv_px;
    (void)delta;
    if (TextTile_InjectActive()) {
        uint16_t t0 = TextTile_Resolve(win, t->col, ncols);
        unsigned limit = GRID_TILE_BITS;

        if ((unsigned)t0 + 2u * (ncols - 1u) + 2u > limit) {
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + ncols));
            return;
        }
        grid_pair_store(p0, t->base + 32u * t0);
        if (ncols > 1u)
            grid_pair_store(p1, t->base + 32u * (t0 + 2u));
        for (c = 0u; c < ncols; ++c) {
            win_set_u8(win, WIN_CURSOR_TILE_X,
                       (uint8_t)(t->col + c - t->cx));
            UpdateTilemap_PreserveCursorX(win,
                (uint16_t)(t0 + 2u * c), (uint16_t)(t0 + 2u * c + 1u));
        }
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + ncols));
        return;
    }

    ty = (unsigned)win_u8(win, WIN_CURSOR_Y)
       + (unsigned)win_u8(win, WIN_CURSOR_TILE_Y);
    for (c = 0u; c < ncols; ++c) {
        uint16_t tp = TextTile_Cell(win, t->col + c, ty);
        const uint8_t *src = (c == 0u) ? p0 : p1;

        if (tp == 0xFFFFu || (unsigned)tp + 1u >= GRID_TILE_BITS) {
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + ncols));
            return;
        }
        grid_pair_store(src, t->base + 32u * tp);
        win_set_u8(win, WIN_CURSOR_TILE_X,
                   (uint8_t)(t->col + c - t->cx));
        UpdateTilemap_PreserveCursorX(win, tp, (uint16_t)(tp + 1u));
    }
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + ncols));
}

/* tm2：win[0x20] 缓冲直写，按像素步进推进缓冲指针。 */
static void grid_emit_tm2(TextPrinter *win, GridTarget *t,
                          const uint8_t *p0, const uint8_t *p1,
                          unsigned ncols, unsigned delta, unsigned phase,
                          unsigned width_px, unsigned adv_px)
{
    uint32_t addr = win_u32(win, WIN_TILE_DATA);
    unsigned i;
    unsigned w0 = width_px >> 3;
    unsigned w1 = (width_px + adv_px) >> 3;
    uint32_t step = (uint32_t)(w1 - w0);
    /* Small 字体（font 2/4）墨迹从 y=6 开始，列内 0..23 留给血条装饰，
     * 只回写 24..63。Normal（font 3 等）墨迹从 y=2 开始，必须整列写入
     * （含背景），否则 y=0..5 是残留脏数据、y=2..5 缺笔画。 */
    unsigned fn = win_u8(win, WIN_FONTNUM_REAL);
    unsigned start = (fn == 2u || fn == 4u) ? (GRID_PAIR_BYTES * 3u / 8u) : 0u;

    (void)phase;
    for (i = start; i < GRID_PAIR_BYTES; ++i)
        ((uint8_t *)(uintptr_t)(addr + i))[0] = p0[i];
    if (ncols > 1u) {
        uint8_t *q = (uint8_t *)(uintptr_t)(addr + GRID_PAIR_BYTES);

        for (i = start; i < GRID_PAIR_BYTES; ++i)
            q[i] = p1[i];
    }
    if (adv_px == 0u || step == 0u)
        step = 1u;
    win_set_u32(win, WIN_TILE_DATA, addr + GRID_PAIR_BYTES * step);
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + delta));
}

/* tm3：tile = TB + 2 + curX + 30*curY，像素游标存 TILE_OFFSET。 */
static void grid_emit_tm3(TextPrinter *win, GridTarget *t,
                          const uint8_t *p0, const uint8_t *p1,
                          unsigned ncols, unsigned delta, unsigned phase,
                          unsigned width_px, unsigned adv_px)
{
    uint16_t t3 = grid_tile_tm3(win, width_px);
    unsigned extra = (ncols > 1u) ? (GRID_TM3_ROW_STRIDE + 1u)
                                  : GRID_TM3_ROW_STRIDE;
    unsigned c0 = width_px >> 3;
    unsigned adv = adv_px ? adv_px : CHS_GLYPH_ADVANCE_JP_PX;

    (void)phase;
    if ((unsigned)t3 + extra >= GRID_TM3_TILE_LIMIT) {
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + delta));
        grid_tm3_wpx_set(win, width_px + adv);
        return;
    }
    grid_tm3_store_col(p0, t->base, t3);
    if (ncols > 1u)
        grid_tm3_store_col(p1, t->base, (uint16_t)(t3 + 1u));
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)c0);
    UpdateTilemap_PreserveCursorX(win, t3,
        (uint16_t)(t3 + GRID_TM3_ROW_STRIDE));
    if (ncols > 1u) {
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(c0 + 1u));
        UpdateTilemap_PreserveCursorX(win, (uint16_t)(t3 + 1u),
            (uint16_t)(t3 + 1u + GRID_TM3_ROW_STRIDE));
    }
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(c0 + ncols));
    grid_tm3_wpx_set(win, width_px + adv);
}

typedef void (*GridLoadFn)(TextPrinter *win, GridTarget *t,
                           uint8_t *p0, uint8_t *p1,
                           unsigned ncols, unsigned phase, uint8_t bg,
                           unsigned wpx);
typedef void (*GridEmitFn)(TextPrinter *win, GridTarget *t,
                           const uint8_t *p0, const uint8_t *p1,
                           unsigned ncols, unsigned delta, unsigned phase,
                           unsigned width_px, unsigned adv_px);
typedef void (*GridSpaceFn)(TextPrinter *win, unsigned phase, unsigned width_px);
typedef void (*GridSkipFn)(TextPrinter *win, GridTarget *t,
                           unsigned delta, unsigned wpx);

/* 每个 textMode 的落址组合（pokeruby sPrintGlyphFuncs[textMode] 的 mode 后端）。 */
typedef struct {
    GridLoadFn load;
    GridEmitFn emit;
    GridSpaceFn space;
    GridSkipFn skip;
} GridModeOps;

/* =====================================================================
 * §10 两个绘制核心（合成像素）+ 每个 textMode 的入口
 * ===================================================================== */
/* 空格（PCS 0x00）：buffered(tm2) 真刷空白字模；tm1 按日版语义写空白表项。 */
/* ARCH: 根因=text_draw.c grid_space_tm2 空格按整格清空未按 phase 落位; 已修根因=按当前 pixel phase 仅清 8px 空格区域并保留前一汉字左半 */
static void grid_space_tm2(TextPrinter *win, unsigned phase, unsigned width_px)
{
    uint32_t addr = win_u32(win, WIN_TILE_DATA);
    uint8_t bg = grid_bg(win);
    unsigned step = ((width_px + CHS_GLYPH_ADVANCE_JP_PX) >> 3)
                  - (width_px >> 3);
    uint8_t cell[GRID_PAIR_BYTES];
    unsigned x, y;

    if (step == 0u)
        step = 1u;
    if (phase == 0u) {
        grid_pair_fill(cell, bg);
        grid_pair_store(cell, addr);
    } else {
        /* 空格从当前 8px 格子的 phase 像素开始，跨到下一格；
         * 保留当前格左半的前一字墨迹，只清空格覆盖的 8px 区域。 */
        grid_pair_load(cell, addr);
        for (y = 0u; y < 16u; ++y)
            for (x = phase; x < 8u; ++x)
                grid_pair_set(cell, x, y, bg);
        grid_pair_store(cell, addr);
        grid_pair_load(cell, addr + GRID_PAIR_BYTES);
        for (y = 0u; y < 16u; ++y)
            for (x = 0u; x < phase; ++x)
                grid_pair_set(cell, x, y, bg);
        grid_pair_store(cell, addr + GRID_PAIR_BYTES);
    }
    win_set_u32(win, WIN_TILE_DATA,
                addr + (uint32_t)GRID_PAIR_BYTES * step);
}

static void grid_space_tm0(TextPrinter *win, unsigned phase, unsigned width_px)
{
    (void)phase;
    (void)width_px;
    win_set_u8(win, WIN_CURSOR_TILE_X,
               (uint8_t)(win_u8(win, WIN_CURSOR_TILE_X) + 1u));
    win_set_u16(win, WIN_TILE_OFFSET,
                (uint16_t)(win_u16(win, WIN_TILE_OFFSET) + 2u));
}

/* tm1 空格 = 日版共有行为：pokeruby src/text.c PrintNextChar 只提前处理控制码，
 * 空格 glyph 0 也走 sPrintGlyphFuncs[textMode]；textMode 1 的
 * PrintGlyph_TextMode1 调 WriteGlyphTilemap_Font0_Font3(win, 0)，它
 *   buffer[0] = tileDataStartOffset + 0 | palette;
 *   buffer[32] = tileDataStartOffset + 1 | palette;
 * 即写 TB/TB+1 空白表项（origin 实测 entry=0x2001），随后 cursorX += 8。
 * 我们此前只推进游标不写，导致之前画在该格的旧字留下（两位数等级的第二位）。
 * 这里照日版原样写，不加相位/视口判据；日版只有一个 if(buffer)，由
 * UpdateTilemap 内部处理。 */
/* ARCH: 根因=text_draw.c grid_space_tm1 空格按整格写空白表项、忽略 phase；旧游标停在共享列；已修根因=tm1 游标为下一空闲列，phase!=0 时 rel 已是共享列后一列，空白表项写 rel 保留共享列前字墨迹，随后推进 rel+1 */
static void grid_space_tm1(TextPrinter *win, unsigned phase, unsigned width_px)
{
    uint16_t tb = win_u16(win, WIN_TILE_BASE);
    uint8_t rel = win_u8(win, WIN_CURSOR_TILE_X);

    (void)phase;
    (void)width_px;
    /* 新不变量：CURSOR_TILE_X 指向下一空闲列。phase==0 时 rel 即空格列；
     * phase!=0 时 rel 已是共享列(rel-1)之后的新列，空白表项仍写 rel，
     * 保留共享列上字形墨迹；写入后推进 rel+1。 */
    UpdateTilemap_PreserveCursorX(win, tb, (uint16_t)(tb + 1u));
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + 1u));
}

static void grid_space_tm3(TextPrinter *win, unsigned phase, unsigned width_px)
{
    unsigned wpx;

    (void)phase;
    (void)width_px;
    win_set_u8(win, WIN_CURSOR_TILE_X,
               (uint8_t)(win_u8(win, WIN_CURSOR_TILE_X) + 1u));
    wpx = grid_tm3_wpx(win) + grid_pcs_advance(win);
    grid_tm3_wpx_set(win, wpx);
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(wpx >> 3));
}

/* 无可画字形时只推进游标：tm3 推像素游标，其余推 tile 列。 */
static void grid_skip_tm3(TextPrinter *win, GridTarget *t,
                          unsigned delta, unsigned wpx)
{
    unsigned w = wpx + grid_pcs_advance(win);

    (void)t;
    (void)delta;
    grid_tm3_wpx_set(win, w);
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(w >> 3));
}

static void grid_skip_other(TextPrinter *win, GridTarget *t,
                            unsigned delta, unsigned wpx)
{
    (void)wpx;
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + delta));
}

/* tm1 无可画字形/空白 PCS：按本字占列（8px 墨迹）推进到下一空闲列。 */
static void grid_skip_tm1(TextPrinter *win, GridTarget *t,
                          unsigned delta, unsigned wpx)
{
    unsigned phase = wpx & 7u;
    unsigned ncols = (phase + CHS_GLYPH_ADVANCE_JP_PX + 7u) >> 3;

    (void)delta;
    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t->rel + ncols));
}

/* tm0 无墨迹字形（8px 空白 PCS）：推进一列 = +1 屏幕列 / +2 tile 偏移。 */
static void grid_skip_tm0(TextPrinter *win, GridTarget *t,
                          unsigned delta, unsigned wpx)
{
    (void)t;
    (void)delta;
    (void)wpx;
    win_set_u8(win, WIN_CURSOR_TILE_X,
               (uint8_t)(win_u8(win, WIN_CURSOR_TILE_X) + 1u));
    win_set_u16(win, WIN_TILE_OFFSET,
                (uint16_t)(win_u16(win, WIN_TILE_OFFSET) + 2u));
}

static const GridModeOps sOpsTm0 = {
    grid_load_tm0, grid_emit_tm0, grid_space_tm0, grid_skip_tm0
};
static const GridModeOps sOpsTm1 = {
    grid_load_tm1, grid_emit_tm1, grid_space_tm1, grid_skip_tm1
};
static const GridModeOps sOpsTm2 = {
    grid_load_tm2, grid_emit_tm2, grid_space_tm2, grid_skip_other
};
static const GridModeOps sOpsTm3 = {
    grid_load_tm3, grid_emit_tm3, grid_space_tm3, grid_skip_tm3
};

static void grid_draw_chs(TextPrinter *win, uint16_t gidx, unsigned phase,
                          unsigned width_px, unsigned width_tokens,
                          const GridModeOps *ops)
{
    GridTarget t;
    uint32_t buf[(2u * GRID_PAIR_BYTES) / 4u];
    uint8_t *p0 = (uint8_t *)(void *)buf;
    uint8_t *p1 = p0 + GRID_PAIR_BYTES;
    unsigned sx, sy, ncols, delta;
    uint8_t fg, bg, sh;
    const uint8_t *g;
    unsigned adv, ink_w, ink_h, pad;
    GridFontSel sel;

    (void)width_tokens;
    grid_font_select(win_u8(win, WIN_FONTNUM_REAL), &sel);
    adv = sel.advance;
    ink_w = sel.ink_w;
    ink_h = sel.ink_h;
    pad = sel.pad;

    ncols = (phase + ink_w + 7u) >> 3;
    delta = (phase + adv) >> 3;
    if (!grid_setup(win, &t, phase) || gidx >= GRID_GLYPH_SLOTS) {
        if (win_u8(win, WIN_TEXTMODE) == 0u && !grid_is_buffered(win)) {
            uint16_t to = win_u16(win, WIN_TILE_OFFSET);
            unsigned raw_rel = win_u8(win, WIN_CURSOR_TILE_X);
            unsigned base_rel = raw_rel - ((phase != 0u && raw_rel != 0u) ? 1u : 0u);

            if (phase != 0u && to >= 2u)
                to = (uint16_t)(to - 2u);
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(base_rel + ncols));
            win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(to + 2u * ncols));
        } else if (win_u8(win, WIN_TEXTMODE) == 1u && !grid_is_buffered(win)) {
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(t.rel + ncols));
        } else {
            win_set_u8(win, WIN_CURSOR_TILE_X,
                       (uint8_t)(win_u8(win, WIN_CURSOR_TILE_X) + delta));
        }
        return;
    }
    g = sel.data + (uint32_t)gidx * GRID_GLYPH_BYTES;
    fg = grid_fg(win);
    bg = grid_bg(win);
    sh = grid_shadow(win);

    ops->load(win, &t, p0, p1, ncols, phase, bg, width_px);
    for (sy = 0u; sy < ink_h; ++sy) {
        unsigned ty = sy + pad;

        if (ty >= 16u)
            break;
        if (!sel.dual) {
            for (sx = 0u; sx < ink_w; ++sx) {
                unsigned dx = phase + sx + 1u;
                uint8_t *p;

                if (!grid_glyph_px(g, sx, ty) || dx >= ncols * 8u)
                    continue;
                p = (dx >> 3) ? p1 : p0;
                if (ty + 1u < 16u)
                    grid_pair_set(p, dx & 7u, ty + 1u, sh);
            }
        }
        for (sx = 0u; sx < ink_w; ++sx) {
            unsigned dx = phase + sx;
            uint8_t px = grid_glyph_px(g, sx, ty);
            uint8_t *p;

            if (!px)
                continue;
            p = (dx >> 3) ? p1 : p0;
            grid_pair_set(p, dx & 7u, ty,
                          (sel.dual && px == 14u) ? sh : fg);
        }
    }
    ops->emit(win, &t, p0, p1, ncols, delta, phase, width_px, adv);
}

static void grid_draw_pcs(TextPrinter *win, uint8_t glyph, unsigned phase,
                          unsigned width_px, const GridModeOps *ops)
{
    GridTarget t;
    uint32_t tmp[GRID_PAIR_BYTES / 4u];
    uint32_t buf[(2u * GRID_PAIR_BYTES) / 4u];
    uint8_t *gp = (uint8_t *)(void *)tmp;
    uint8_t *p0 = (uint8_t *)(void *)buf;
    uint8_t *p1 = p0 + GRID_PAIR_BYTES;
    uint8_t *up = 0;
    uint8_t *lo = 0;
    uint8_t fn, fg, bg, sh;
    int shadowed;
    unsigned sx, sy, ncols, delta;
    unsigned adv_px = grid_pcs_advance(win);

    /* 字模本体保持 8px 覆盖范围；只有步进按 FC 14 缩短。 */
    ncols = (phase + CHS_GLYPH_ADVANCE_JP_PX + 7u) >> 3;
    delta = (phase + adv_px) >> 3;

    if (glyph == 0x00u) {
        /* buffered 窗（tm2）：空格就是「画空白字模」——必须真的把本格
         * 刷成背景色并推进 64B，否则旧数字残影留在缓冲里（BUG-5：
         * HP 377/115，Lv36 的「3」残留在 HP 首格）。这是通用打印语义，
         * 不是场景特判：日版空格走 FontFunc 画空白字模，结果相同。
         * 血条框 up 片装饰由游戏侧 MonName_HealthboxCopy 负责，渲染器
         * 只写 dn 片（见 docs/通用/13-AI编程架构门禁规范.md）。 */
        ops->space(win, phase, width_px);
        return;
    }
    if (!grid_setup(win, &t, phase)) {
        ops->skip(win, &t, delta, width_px);
        return;
    }
    fn = win_u8(win, WIN_FONTNUM_REAL);
    fg = grid_fg(win);
    bg = grid_bg(win);
    sh = grid_shadow(win);
    /* 所有 PCS 单字节（含 ！？。：等标点）都由原版 JP 字体取模，不再有 CHS Sym 标点库。 */
    shadowed = FontIsShadowed(fn);
    GetGlyphTilePointers_Origin(fn, glyph, &up, &lo);
    if (!up || !lo) {
        ops->skip(win, &t, delta, width_px);
        return;
    }
    if (shadowed) {
        grid_copy32(gp, up);
        grid_copy32(gp + 32u, lo);
    } else {
        CopyGlyph1bppTo4bpp_Origin(up, gp, 1u, 0u);
        CopyGlyph1bppTo4bpp_Origin(lo, gp + 32u, 1u, 0u);
    }
    {
        unsigned i;
        int blank = 1;

        for (i = 0u; i < GRID_PAIR_BYTES; ++i) {
            uint8_t byte = gp[i];

            if ((byte & 0x0Fu) != 0u || (byte >> 4) != 0u) {
                blank = 0;
                break;
            }
        }
        if (blank) {
            ops->skip(win, &t, delta, width_px);
            return;
        }
    }

    ops->load(win, &t, p0, p1, ncols, phase, bg, width_px);
    for (sy = 0u; sy < 16u; ++sy) {
        for (sx = 0u; sx < 8u; ++sx) {
            unsigned dx = phase + sx;
            uint8_t *p = (dx >> 3) ? p1 : p0;
            uint8_t v = grid_pair_px(gp, sx, sy);
            uint8_t nv = (v == 0u) ? bg
                       : ((shadowed && v == 14u) ? sh : fg);

            grid_pair_set(p, dx & 7u, sy, nv);
        }
    }
    ops->emit(win, &t, p0, p1, ncols, delta, phase, width_px, adv_px);
}

/* =====================================================================
 * §11 每个 textMode 的入口（主文件 sPrintGlyphFuncs[textMode] 指向它们）
 *
 * buffered 优先（tm2 或模板 tilemap=NULL），与拆分前的 grid_emit 判据一致。
 * tm4/5/6：当前没有任何模板使用（README §10 / 窗口静态分析 §4），按「明确
 * no-op 并记录」处理，不臆造未验证的 tilemap-only writer。
 * ===================================================================== */
static int grid_print(TextPrinter *win, uint8_t c, uint16_t gidx,
                      unsigned wpx, int is_chs, const GridModeOps *ops)
{
    if (is_chs)
        grid_draw_chs(win, gidx, wpx & 7u, wpx, 0u, ops);
    else
        grid_draw_pcs(win, c, wpx & 7u, wpx, ops);
    return 1;
}

int PrintGlyph_TextMode0(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    const GridModeOps *ops = grid_is_buffered(win) ? &sOpsTm2 : &sOpsTm0;

    return grid_print(win, c, gidx, wpx, is_chs, ops);
}

int PrintGlyph_TextMode1(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    const GridModeOps *ops = grid_is_buffered(win) ? &sOpsTm2 : &sOpsTm1;

    return grid_print(win, c, gidx, wpx, is_chs, ops);
}

int PrintGlyph_TextMode2(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    /* textMode==2 时 grid_is_buffered() 恒真，直接走缓冲落址。 */
    return grid_print(win, c, gidx, wpx, is_chs, &sOpsTm2);
}

int PrintGlyph_TextMode3(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    const GridModeOps *ops = grid_is_buffered(win) ? &sOpsTm2 : &sOpsTm3;

    return grid_print(win, c, gidx, wpx, is_chs, ops);
}

int PrintGlyph_TextMode4(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    /* 无模板使用：明确 no-op（不绘制、不推进），见 §11 头注释。 */
    (void)win;
    (void)c;
    (void)gidx;
    (void)wpx;
    (void)is_chs;
    return 1;
}

int PrintGlyph_TextMode5(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    (void)win;
    (void)c;
    (void)gidx;
    (void)wpx;
    (void)is_chs;
    return 1;
}

int PrintGlyph_TextMode6(TextPrinter *win, uint8_t c, uint16_t gidx,
                         unsigned wpx, int is_chs)
{
    (void)win;
    (void)c;
    (void)gidx;
    (void)wpx;
    (void)is_chs;
    return 1;
}
