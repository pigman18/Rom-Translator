/* PrintNextChar_hook.c — Ruby 共享文本渲染器（单文件），依据 origin PrintNextChar
 * @0x080032F8 反汇编 + GDB 探针：控制码 FA..FF 走状态机，其余字符（含空格 0）
 * 查 sPrintGlyphFuncs[textMode]（表 0x081BB3AC）：tm0 线性 TB+TOFF；tm1 写/分配 tile
 * 并写 tilemap；tm2 WIN_TILE_DATA 缓冲直写；tm3 TB+2+(CX+ctx)+30*(CY+cty)。
 * fontNum=4 为 Small（10px），0/3 为 Normal（12px）；列共享用行像素游标。 */
#include "game.h"
#include "text_grid.h"
#include "text_tile.h"
#define TPL_TILE_DATA    0x0C
#define TPL_TILEMAP      0x10
#define TPL_DEFAULT_FONT 0x08
enum {
    ST_END = 0, ST_BEGIN, ST_RENDER, ST_WAIT_SOUND_1, ST_PAUSE,
    ST_WAIT_BUTTON, ST_NEWLINE, ST_PLACEHOLDER, ST_WAIT_CLEAR, ST_WAIT_SCROLL,
    ST_WAIT_SOUND
};
#define FC_FG            1u
#define FC_BG            2u
#define FC_SHADOW        3u
#define FC_ALLCOLORS     4u
#define FC_PALETTE       5u
#define FC_FONT          6u
#define FC_DEFAULTFONT   7u
#define FC_PAUSE         8u
#define FC_WAITBUTTON    9u
#define FC_WAITSOUND     10u
#define FC_PLAYBGM       11u
#define FC_PLAYSE        12u
#define FC_ESCAPE        13u
#define FC_SHIFT_TILE_X  14u
#define FC_SHIFT_TILE_Y  15u
#define FC_CLEARWINDOW   16u
#define FC_PCS_SPACING   0x14u
#define FC_LINE_OFFSET   0x17u
static int win_buffered(TextPrinter *win)
{
    const uint8_t *tpl = win_template(win);
    return win_u8(win, WIN_TEXTMODE) == 2u
        || (tpl != 0 && win_u32(tpl, TPL_TILEMAP) == 0u);
}
static int win_is_tm3(TextPrinter *win)
{
    return win_u8(win, WIN_TEXTMODE) == 3u && !win_buffered(win);
}
static unsigned pcs_advance(TextPrinter *win)
{
    unsigned tm = win_u8(win, WIN_TEXTMODE);
    unsigned sp;
    if (win_buffered(win) || (tm != 3u && tm != 1u))
        return CHS_GLYPH_ADVANCE_JP_PX;
    sp = win_u8(win, WIN_PCS_SPACING);
    if (sp == 0u || sp > CHS_GLYPH_ADVANCE_JP_PX)
        return CHS_GLYPH_ADVANCE_JP_PX;
    return sp;
}
typedef struct {
    const uint8_t *data;
    unsigned adv, iw, ih, pad;
} FontSel;
static void font_select(uint8_t fn, FontSel *s)
{
    if (fn == 4u) {
        s->data = (const uint8_t *)(uintptr_t)ADDR_FONT_CHS_SMALL;
        s->adv = CHS_GLYPH_ADVANCE_SMALL;
        s->iw = CHS_INK_SMALL_W;
        s->ih = CHS_INK_SMALL_H;
        s->pad = CHS_INK_SMALL_TOP;
    } else {
        s->data = (const uint8_t *)(uintptr_t)ADDR_FONT_CHS_NORMAL;
        s->adv = CHS_GLYPH_ADVANCE_PX;
        s->iw = GRID_INK_W;
        s->ih = CHS_INK_NORMAL_H;
        s->pad = CHS_INK_NORMAL_TOP;
    }
}
static uint8_t chs_px(const uint8_t *g, unsigned x, unsigned y)
{
    unsigned tile = (x >> 3) * 2u + (y >> 3);
    unsigned off = tile * 32u + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = g[off];
    return (x & 1u) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0xFu);
}
static uint8_t pcs_px(const uint8_t *g, unsigned x, unsigned y)
{
    unsigned off = (y >= 8u ? 32u : 0u) + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = g[off];
    return (x & 1u) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0xFu);
}
static void pcs_load(uint8_t fn, uint8_t glyph, uint8_t *out)
{
    uint8_t *up = 0, *lo = 0;
    unsigned i;
    GetGlyphTilePointers_Origin(fn, glyph, &up, &lo);
    if (!up || !lo) {
        for (i = 0u; i < 64u; ++i)
            out[i] = 0u;
        return;
    }
    if (FontIsShadowed(fn)) {
        for (i = 0u; i < 32u; ++i) {
            out[i] = up[i];
            out[32u + i] = lo[i];
        }
    } else {
        CopyGlyph1bppTo4bpp_Origin(up, out, 1u, 0u);
        CopyGlyph1bppTo4bpp_Origin(lo, out + 32u, 1u, 0u);
    }
}
static void tile_load(uint8_t *dst, uint32_t addr)
{
    const volatile uint32_t *s = (const volatile uint32_t *)(uintptr_t)addr;
    uint32_t *d = (uint32_t *)(void *)dst;
    unsigned i;
    for (i = 0u; i < 8u; ++i)
        d[i] = s[i];
}
static void tile_store(const uint8_t *src, uint32_t addr)
{
    volatile uint32_t *d = (volatile uint32_t *)(uintptr_t)addr;
    const uint32_t *s = (const uint32_t *)(const void *)src;
    unsigned i;
    for (i = 0u; i < 8u; ++i)
        d[i] = s[i];
}
static void buf_set_px(uint8_t *col, unsigned x, unsigned y, uint8_t v)
{
    unsigned off = (y >= 8u ? 32u : 0u) + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = col[off];
    if (x & 1u)
        col[off] = (uint8_t)((b & 0x0Fu) | (uint8_t)(v << 4));
    else
        col[off] = (uint8_t)((b & 0xF0u) | (uint8_t)(v & 0x0Fu));
}
/* 单列绘制：只写 [phase, ncols*8) 内像素；low_delta=下片相对上片字节距离。 */
static void paint_col(unsigned c, unsigned ncols, uint32_t ua, uint32_t low_delta,
                      unsigned phase, const uint8_t *g, int is_chs, unsigned pad,
                      unsigned iw, unsigned ih, int shadowed, uint8_t fg,
                      uint8_t bg, uint8_t sh)
{
    uint8_t col[64];
    unsigned y, x;
    tile_load(col, ua);
    tile_load(col + 32u, ua + low_delta);
    for (y = 0u; y < 16u; ++y) {
        for (x = 0u; x < 8u; ++x) {
            unsigned gx = c * 8u + x;
            unsigned sx;
            uint8_t v;
            if (gx < phase || gx >= ncols * 8u)
                continue;
            sx = gx - phase;
            if (is_chs)
                v = (sx < iw && y >= pad && y < pad + ih)
                    ? chs_px(g, sx, y) : 0u;
            else
                v = (sx < 8u) ? pcs_px(g, sx, y) : 0u;
            if (v == 0u)
                v = bg;
            else if (v == 14u && shadowed)
                v = sh;
            else
                v = fg;
            buf_set_px(col, x, y, v);
        }
    }
    tile_store(col, ua);
    tile_store(col + 32u, ua + low_delta);
}
/* tm1 tile 槽分配：槽池 240 对 0x008..0x1E7；表 0x0203E100 起 512×4B，
 * 键=(窗口低20位,列&31,行&31)；分配前避开已启用 BG tilemap 引用的 tile。 */
#define CELL_KEY_BASE 0x0203E100u
#define CELL_TABLE_N  512u
#define CELL_PAIRS    240u
#define CELL_OWNED    0x80000000u
#define CELL_KMASK    0x7FFFFFFFu
static uint16_t cell_pair_tile(unsigned j)
{
    return (uint16_t)(0x008u + 2u * j);
}
static void cell_bg_used(uint32_t *used)
{
    unsigned i, n, dc = *(const volatile uint16_t *)(uintptr_t)0x04000000u;
    for (i = 0u; i < 64u; ++i)
        used[i] = 0u;
    for (n = 0u; n < 4u; ++n) {
        unsigned cnt, cb, sb, sz, bytes, count;
        uint32_t mb;
        const volatile uint16_t *m;
        if (!(dc & (1u << (8u + n))))
            continue;
        cnt = *(const volatile uint16_t *)(uintptr_t)(0x04000008u + 2u * n);
        cb = (cnt >> 2) & 3u; sb = (cnt >> 8) & 0x1Fu; sz = (cnt >> 14) & 3u;
        bytes = (sz == 3u) ? 0x2000u : (sz ? 0x1000u : 0x800u);
        count = bytes >> 1; mb = 0x06000000u + sb * 0x800u;
        m = (const volatile uint16_t *)(uintptr_t)mb;
        for (i = 0u; i < count; ++i) {
            unsigned g = (cb * 512u + (m[i] & 0x3FFu)) & 0x7FFu;
            used[g >> 5] |= 1u << (g & 31u);
        }
        for (i = (mb - 0x06000000u) >> 5;
             i < ((mb - 0x06000000u) + bytes) >> 5; ++i)
            if (i < 2048u)
                used[i >> 5] |= 1u << (i & 31u);
    }
}
static int cell_pair_free(const uint32_t *used, uint32_t base, uint16_t t)
{
    unsigned g = ((base - 0x06000000u) >> 5) + t;
    if (g + 1u >= 2048u) return 0;
    if (used[g >> 5] & (1u << (g & 31u))) return 0;
    if (used[(g + 1u) >> 5] & (1u << ((g + 1u) & 31u))) return 0;
    return 1;
}
/* charBase=1 固定字模块：PocketName 80..87/90..97、状态文本 AB..C9、状态图标 18C..1A7 */
static int cell_tile_reserved(unsigned t)
{
    return (t >= 0x80u && t <= 0x87u) || (t >= 0x90u && t <= 0x97u)
        || (t >= 0xABu && t <= 0xC9u) || (t >= 0x18Cu && t <= 0x1A7u);
}
static int cell_pair_reserved(uint32_t base, uint16_t t)
{
    if (base != 0x06004000u) return 0;
    return cell_tile_reserved(t) || cell_tile_reserved((unsigned)t + 1u);
}
static int cell_pair_blank(uint32_t base, uint16_t t)
{
    const volatile uint32_t *p =
        (const volatile uint32_t *)(uintptr_t)(base + 32u * t);
    unsigned i;
    for (i = 0u; i < 16u; ++i)
        if (p[i] != 0u) return 0;
    return 1;
}
static uint16_t cell_tile(void *winp, unsigned x, unsigned y,
                          const uint16_t *map, uint32_t base)
{
    volatile uint32_t *k = (volatile uint32_t *)(uintptr_t)CELL_KEY_BASE;
    unsigned wl = ((unsigned)(uintptr_t)winp >> 2) & 0xFFFFFu;
    unsigned key = ((wl << 10) | ((x & 31u) << 5) | (y & 31u)) + 1u;
    unsigned pass, i, j;
    int have_used = 0;
    uint32_t bg_used[64];
    for (pass = 0u; pass < 3u; ++pass) {
        j = (key * 2654435761u) >> 23;
        for (i = 0u; i < CELL_TABLE_N; ++i) {
            if (j < CELL_PAIRS) {
                unsigned v = k[j], owned = (v != 0u), t = cell_pair_tile(j);
                if ((v & CELL_KMASK) == key) return t;
                if (v == 0u || v == CELL_OWNED) {
                    if (!have_used) { cell_bg_used(bg_used); have_used = 1; }
                    if (cell_pair_free(bg_used, base, t)
                        && !cell_pair_reserved(base, t)
                        && (owned || base != 0x06004000u
                            || cell_pair_blank(base, t))) {
                        k[j] = key | CELL_OWNED;
                        return t;
                    }
                }
            }
            j = (j + 1u) & (CELL_TABLE_N - 1u);
        }
        if (pass == 0u && map) {
            uint32_t used[32];
            unsigned yy, xx;
            for (i = 0u; i < 32u; ++i) used[i] = 0u;
            for (yy = 0u; yy < 20u; ++yy)
                for (xx = 0u; xx < 32u; ++xx) {
                    unsigned e = map[yy * 32u + xx] & 0x3FFu;
                    used[e >> 5] |= 1u << (e & 31u);
                }
            for (i = 0u; i < CELL_PAIRS; ++i) {
                unsigned v = k[i], t;
                if ((v & CELL_KMASK) == 0u) continue;
                t = cell_pair_tile(i);
                if (!(used[t >> 5] & (1u << (t & 31u)))
                    && !(used[(t + 1u) >> 5] & (1u << ((t + 1u) & 31u))))
                    k[i] = CELL_OWNED;
            }
        } else if (pass == 1u) {
            for (i = 0u; i < CELL_PAIRS; ++i)
                if (k[i] != 0u) k[i] = CELL_OWNED;
        }
    }
    if (!have_used) cell_bg_used(bg_used);
    for (i = 0u; i < CELL_PAIRS; ++i) {
        unsigned v = k[i], t = cell_pair_tile(i);
        if ((v == 0u || v == CELL_OWNED) && cell_pair_free(bg_used, base, t)
            && !cell_pair_reserved(base, t)
            && (v == CELL_OWNED || base != 0x06004000u
                || cell_pair_blank(base, t))) {
            k[i] = key | CELL_OWNED;
            return t;
        }
    }
    for (i = 0u; i < CELL_PAIRS; ++i) {
        unsigned v = k[i], t = cell_pair_tile(i);
        if (v == CELL_OWNED && cell_pair_free(bg_used, base, t)
            && !cell_pair_reserved(base, t)) {
            k[i] = key | CELL_OWNED;
            return t;
        }
    }
    j = (key * 2654435761u) >> 23;
    while (cell_pair_reserved(base, cell_pair_tile(j)))
        j = (j + 1u >= CELL_PAIRS) ? 0u : j + 1u;
    k[j] = key | CELL_OWNED;
    return cell_pair_tile(j);
}
#define TT_INJECT ((volatile TextTileInject *)(uintptr_t)TT_INJECT_BASE)
void TextTile_InjectBegin(uint16_t col0, uint16_t col_mask, uint16_t row_base,
                          uint16_t shared_mask, uint16_t shared_base)
{
    volatile TextTileInject *j = TT_INJECT;
    unsigned i;
    j->col0 = col0;
    j->col_mask = col_mask;
    j->row_base = row_base;
    j->shared_mask = shared_mask;
    j->shared_base = shared_base;
    for (i = 0u; i < 10u; ++i)
        j->reserved[i] = 0u;
    j->magic = TT_INJECT_MAGIC;
}
void TextTile_InjectEnd(void)
{
    TT_INJECT->magic = 0u;
}
int TextTile_InjectActive(void)
{
    return TT_INJECT->magic == TT_INJECT_MAGIC;
}
static uint16_t inject_tile(unsigned col)
{
    volatile TextTileInject *j = TT_INJECT;
    unsigned rel, i, n, mask, base;
    rel = col - j->col0;
    if (col >= j->col0 && rel < 16u && (j->col_mask & (1u << rel))) {
        mask = j->col_mask;
        base = j->row_base;
    } else if (j->shared_mask != 0u && col >= j->col0 && rel < 16u
               && (j->shared_mask & (1u << rel))) {
        mask = j->shared_mask;
        base = j->shared_base;
    } else {
        return 0xFFFFu;
    }
    n = 0u;
    for (i = 0u; i < rel; ++i) {
        if (mask & (1u << i))
            ++n;
    }
    return (uint16_t)(base + n * 2u);
}
/* ===================== 按 textMode 打印一个字形 ===================== */
typedef struct {
    unsigned tm, phase, ncols, delta;
    uint32_t base;
    uint8_t *g;
    int is_chs, shadowed;
    unsigned iw, ih, pad, adv;
    uint8_t fg, bg, sh;
} GlyphCtx;
static void draw_glyph(TextPrinter *win, uint8_t c, uint16_t gidx, int is_chs,
                       unsigned wpx)
{
    GlyphCtx x;
    const uint8_t *tpl = win_template(win);
    uint8_t gbuf[64];
    x.tm = win_u8(win, WIN_TEXTMODE);
    x.fg = win_u8(win, WIN_COLOR_C);
    x.bg = win_u8(win, WIN_COLOR_D);
    x.sh = win_u8(win, WIN_COLOR_E);
    x.is_chs = is_chs;
    if (is_chs) {
        FontSel fs;
        font_select(win_u8(win, WIN_FONTNUM_REAL), &fs);
        if (gidx >= GRID_GLYPH_SLOTS)
            return;
        x.g = (uint8_t *)(uintptr_t)(fs.data + (uint32_t)gidx * GRID_GLYPH_BYTES);
        x.iw = fs.iw;
        x.ih = fs.ih;
        x.pad = fs.pad;
        x.adv = fs.adv;
        x.shadowed = 1;
    } else {
        pcs_load(win_u8(win, WIN_FONTNUM_REAL), c, gbuf);
        x.g = gbuf;
        x.iw = 8u;
        x.ih = 16u;
        x.pad = 0u;
        x.adv = pcs_advance(win);
        x.shadowed = FontIsShadowed(win_u8(win, WIN_FONTNUM_REAL));
    }
    x.phase = wpx & 7u;
    x.ncols = (x.phase + x.iw + 7u) >> 3;
    x.delta = (x.phase + x.adv) >> 3;
    if (win_buffered(win)) {
        /* tm2：WIN_TILE_DATA 缓冲直写，每列 64B，指针按覆盖列数推进 */
        uint32_t addr = win_u32(win, WIN_TILE_DATA);
        unsigned ci;
        for (ci = 0u; ci < x.ncols; ++ci)
            paint_col(ci, x.ncols, addr + 64u * ci, 32u, x.phase, x.g,
                      is_chs, x.pad, x.iw, x.ih, x.shadowed, x.fg, x.bg, x.sh);
        if (x.delta == 0u)
            win_set_u32(win, WIN_TILE_DATA, addr + 64u);
        else
            win_set_u32(win, WIN_TILE_DATA, addr + 64u * x.delta);
        return;
    }
    if (x.tm >= 4u || !tpl)
        return;
    x.base = win_u32(tpl, TPL_TILE_DATA);
    if (x.base == 0u)
        return;
    if (x.tm == 1u)
        x.bg = tpl[6];
    if (x.tm == 0u) {
        /* 线性：tile = TB + TOFF；每列一对 tile（+2），下片 +1 */
        unsigned rel = win_u8(win, WIN_CURSOR_TILE_X);
        uint16_t to = win_u16(win, WIN_TILE_OFFSET);
        uint16_t lt;
        unsigned i;
        if (x.phase && rel)
            rel--;
        if (x.phase && to >= 2u)
            to = (uint16_t)(to - 2u);
        lt = (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + to);
        if ((unsigned)lt + 2u * x.ncols > GRID_TILE_BITS) {
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + x.ncols));
            win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(to + 2u * x.ncols));
            return;
        }
        for (i = 0u; i < x.ncols; ++i) {
            paint_col(i, x.ncols, x.base + 32u * (lt + 2u * i), 32u, x.phase,
                      x.g, is_chs, x.pad, x.iw, x.ih, x.shadowed, x.fg, x.bg, x.sh);
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + i));
            UpdateTilemap_PreserveCursorX(win, (uint16_t)(lt + 2u * i),
                                          (uint16_t)(lt + 2u * i + 1u));
        }
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + x.ncols));
        win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(to + 2u * x.ncols));
    } else if (x.tm == 3u) {
        /* 30 行距线性：tile = TB+2+(CX+wpx>>3)+30*(CY+cty)，下片 +30 */
        unsigned cx = win_u8(win, WIN_CURSOR_X);
        unsigned ty = (unsigned)win_u8(win, WIN_CURSOR_Y)
                    + win_u8(win, WIN_CURSOR_TILE_Y);
        unsigned c0 = wpx >> 3;
        uint16_t t3 = (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + 2u
                      + cx + c0 + GRID_TM3_ROW_STRIDE * ty);
        unsigned extra = (x.ncols > 1u) ? (GRID_TM3_ROW_STRIDE + 1u)
                                        : GRID_TM3_ROW_STRIDE;
        unsigned i;
        if ((unsigned)t3 + extra >= GRID_TM3_TILE_LIMIT) {
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(c0 + x.ncols));
            win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(wpx + x.adv));
            return;
        }
        for (i = 0u; i < x.ncols; ++i) {
            uint16_t tp = (uint16_t)(t3 + i);
            paint_col(i, x.ncols, x.base + 32u * tp, GRID_TM3_ROW_STRIDE * 32u,
                      x.phase, x.g, is_chs, x.pad, x.iw, x.ih, x.shadowed,
                      x.fg, x.bg, x.sh);
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(c0 + i));
            UpdateTilemap_PreserveCursorX(win, tp,
                (uint16_t)(tp + GRID_TM3_ROW_STRIDE));
        }
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(c0 + x.ncols));
        win_set_u16(win, WIN_TILE_OFFSET, (uint16_t)(wpx + x.adv));
    } else if (x.tm == 1u) {
        /* tm1：原版只按 font 映射写 tilemap；汉字无法预载 → 分配 tile 自绘 */
        unsigned cx = win_u8(win, WIN_CURSOR_X);
        unsigned rel = win_u8(win, WIN_CURSOR_TILE_X);
        unsigned ty = (unsigned)win_u8(win, WIN_CURSOR_Y)
                    + win_u8(win, WIN_CURSOR_TILE_Y);
        const uint16_t *map =
            (const uint16_t *)(uintptr_t)win_u32(tpl, TPL_TILEMAP);
        unsigned i;
        if (TextTile_InjectActive() && map) {
            uint16_t it = inject_tile(cx + rel);
            if (it != 0xFFFFu) {
                if ((unsigned)it + 2u * (x.ncols - 1u) + 2u > GRID_TILE_BITS) {
                    win_set_u8(win, WIN_CURSOR_TILE_X,
                               (uint8_t)(rel + x.delta));
                    return;
                }
                for (i = 0u; i < x.ncols; ++i) {
                    uint16_t tp = (uint16_t)(it + 2u * i);
                    paint_col(i, x.ncols, x.base + 32u * tp, 32u, x.phase,
                              x.g, is_chs, x.pad, x.iw, x.ih, x.shadowed,
                              x.fg, x.bg, x.sh);
                    win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + i));
                    UpdateTilemap_PreserveCursorX(win, tp,
                                                  (uint16_t)(tp + 1u));
                }
                win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + x.delta));
                return;
            }
        }
        for (i = 0u; i < x.ncols; ++i) {
            uint16_t tp = cell_tile(win, cx + rel + i, ty, map, x.base);
            paint_col(i, x.ncols, x.base + 32u * tp, 32u, x.phase, x.g,
                      is_chs, x.pad, x.iw, x.ih, x.shadowed, x.fg, x.bg, x.sh);
            win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + i));
            UpdateTilemap_PreserveCursorX(win, tp, (uint16_t)(tp + 1u));
        }
        win_set_u8(win, WIN_CURSOR_TILE_X, (uint8_t)(rel + x.delta));
    }
}
static unsigned fc_args(uint8_t t)
{
    switch (t) {
    case FC_FG: case FC_BG: case FC_SHADOW: case FC_PALETTE:
    case FC_FONT: case FC_PAUSE: case FC_SHIFT_TILE_X:
    case FC_SHIFT_TILE_Y: case FC_ESCAPE:
    case 0x11u: case 0x12u: case 0x13u: case FC_PCS_SPACING:
    case FC_LINE_OFFSET:
        return 1u;
    case FC_ALLCOLORS:
        return 3u;
    case FC_PLAYBGM: case FC_PLAYSE:
        return 2u;
    default:
        return 0u;
    }
}
static void draw_down_arrow(TextPrinter *win)
{
    win_set_u16(win, WIN_DOWN_ARROW_COUNTER, 0u);
    ((void (*)(TextPrinter *))(ADDR_DRAW_INITIAL_DOWN_ARROW_BODY | 1u))(win);
}
static int ext_ctrl(TextPrinter *win, const uint8_t *text, uint16_t next)
{
    uint8_t type = text[next];
    uint16_t p = (uint16_t)(next + 1u);
    switch (type) {
    case FC_FG:
        win_set_u8(win, WIN_COLOR_C, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case FC_BG:
        win_set_u8(win, WIN_COLOR_D, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case FC_SHADOW:
        win_set_u8(win, WIN_COLOR_E, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case FC_ALLCOLORS:
        win_set_u8(win, WIN_COLOR_C, text[p]);
        win_set_u8(win, WIN_COLOR_D, text[p + 1u]);
        win_set_u8(win, WIN_COLOR_E, text[p + 2u]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 3u));
        return 2;
    case FC_PALETTE:
        win_set_u8(win, WIN_PALETTE, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case FC_FONT:
        win_set_u8(win, WIN_FONTNUM_REAL, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case FC_DEFAULTFONT: {
        const uint8_t *tpl = win_template(win);
        win_set_u8(win, WIN_FONTNUM_REAL,
                   tpl ? tpl[TPL_DEFAULT_FONT] : 0u);
        win_set_u16(win, WIN_TEXT_INDEX, p);
        return 2;
    }
    case FC_PAUSE:
        win_set_u8(win, WIN_DELAY, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        win_set_u16(win, WIN_STATE, ST_PAUSE);
        return 2;
    case FC_WAITBUTTON:
        win_set_u16(win, WIN_TEXT_INDEX, p);
        win_set_u16(win, WIN_STATE, ST_WAIT_BUTTON);
        return 2;
    case FC_WAITSOUND:
        win_set_u16(win, WIN_TEXT_INDEX, p);
        win_set_u16(win, WIN_STATE, ST_WAIT_SOUND);
        return 2;
    case FC_PLAYBGM:
        ((void (*)(uint32_t))(ADDR_PLAY_BGM | 1u))(
            (uint32_t)text[p] | ((uint32_t)text[p + 1u] << 8));
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 2u));
        return 2;
    case FC_PLAYSE:
        ((void (*)(uint32_t))(ADDR_PLAY_SE | 1u))(
            (uint32_t)text[p] | ((uint32_t)text[p + 1u] << 8));
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 2u));
        return 2;
    case FC_ESCAPE:
        win_set_u16(win, WIN_TEXT_INDEX, p);
        return 1;
    case FC_SHIFT_TILE_X:
        win_set_u8(win, WIN_CURSOR_TILE_X,
                   (uint8_t)(win_u8(win, WIN_CURSOR_TILE_X) + text[p]));
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 1;
    case FC_SHIFT_TILE_Y:
        win_set_u8(win, WIN_CURSOR_TILE_Y,
                   (uint8_t)(win_u8(win, WIN_CURSOR_TILE_Y) + text[p]));
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 1;
    case FC_CLEARWINDOW:
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 2u));
        return 2;
    case FC_PCS_SPACING:
        win_set_u8(win, WIN_PCS_SPACING, text[p]);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case FC_LINE_OFFSET:
        if (win_is_tm3(win)) {
            win_set_u16(win, WIN_TILE_OFFSET,
                        (uint16_t)(win_u16(win, WIN_TILE_OFFSET) + text[p]));
        } else {
            win_set_u16(win, WIN_LINE_WPX,
                        (uint16_t)(win_u16(win, WIN_LINE_WPX) + text[p]));
        }
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    case 0x11u:
    case 0x12u:
    case 0x13u:
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(p + 1u));
        return 2;
    default:
        return 0u;
    }
}
static int do_control(TextPrinter *win, uint8_t c, uint16_t next)
{
    switch (c) {
    case 0xFA:
        draw_down_arrow(win);
        win_set_u16(win, WIN_STATE, ST_WAIT_SCROLL);
        return 2;
    case 0xFB:
        draw_down_arrow(win);
        win_set_u16(win, WIN_STATE, ST_WAIT_CLEAR);
        win_set_u16(win, WIN_LINE_WPX, 0u);
        if (win_is_tm3(win))
            win_set_u16(win, WIN_TILE_OFFSET, 0u);
        return 2;
    case 0xFC: {
        const uint8_t *text =
            (const uint8_t *)(uintptr_t)win_u32(win, WIN_TEXT_PTR);
        return ext_ctrl(win, text, next);
    }
    case 0xFD:
        win_set_u16(win, WIN_STATE, ST_PLACEHOLDER);
        return 2;
    case 0xFE:
        win_set_u16(win, WIN_STATE, ST_NEWLINE);
        win_set_u16(win, WIN_LINE_WPX, 0u);
        if (win_is_tm3(win))
            win_set_u16(win, WIN_TILE_OFFSET, 0u);
        return 2;
    case 0xFF:
        win_set_u16(win, WIN_STATE, ST_END);
        return 0;
    default:
        return 1;
    }
}
uint32_t GetStringWidth(const uint8_t *buf, uint32_t max_bytes)
{
    uint32_t w = 0u, i = 0u;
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
            i += 2u + fc_args(t);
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
uint16_t GetStringWidthColumns(const uint8_t *buf)
{
    uint32_t cur = 0u, best = 0u, i = 0u;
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
            i += 2u + fc_args(buf[i + 1u]);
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
/* InitTextPrinter 入口（P01c）：清掉本引擎的行像素游标与半角步进。 */
void TextEngine_Init(TextPrinter *win)
{
    if (!win)
        return;
    win_set_u16(win, WIN_LINE_WPX, 0u);
    win_set_u8(win, WIN_PCS_SPACING, 0u);
}
int PrintNextChar_Hook(TextPrinter *win)
{
    uint16_t index, gidx;
    const uint8_t *text, *p;
    uint8_t c;
    unsigned wpx;
    int is_tm3, fresh;
    if (!win)
        return 0;
    index = win_u16(win, WIN_TEXT_INDEX);
    text = (const uint8_t *)(uintptr_t)win_u32(win, WIN_TEXT_PTR);
    if (!text)
        return 0;
    p = text + index;
    c = *p;
    is_tm3 = win_is_tm3(win);
    fresh = (index == 0u && win_u8(win, WIN_CURSOR_TILE_X) == 0u);
    if (fresh) {
        win_set_u8(win, WIN_PCS_SPACING, 0u);
        if (is_tm3)
            win_set_u16(win, WIN_TILE_OFFSET, 0u);
        else
            win_set_u16(win, WIN_LINE_WPX, 0u);
    }
    win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(index + 1u));
    if (c >= PCS_CTRL_BASE)
        return do_control(win, c, (uint16_t)(index + 1u));
    wpx = is_tm3 ? (fresh ? 0u : (unsigned)win_u16(win, WIN_TILE_OFFSET))
                 : (unsigned)win_u16(win, WIN_LINE_WPX);
    if (c == 0xF7u && p[1] == 0u) {
        FontSel sel;
        gidx = (uint16_t)(GRID_LEAD_ADJUST(p[2]) * 256u + (unsigned)p[3]);
        draw_glyph(win, c, gidx, 1, wpx);
        font_select(win_u8(win, WIN_FONTNUM_REAL), &sel);
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(index + 4u));
        if (!is_tm3)
            win_set_u16(win, WIN_LINE_WPX, (uint16_t)(wpx + sel.adv));
        return 1;
    }
    draw_glyph(win, c, 0u, 0, wpx);
    if (!is_tm3)
        win_set_u16(win, WIN_LINE_WPX, (uint16_t)(wpx + pcs_advance(win)));
    return 1;
}
