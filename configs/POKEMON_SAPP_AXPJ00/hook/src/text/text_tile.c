/* =====================================================================================
 * text_tile.c — tm1 tile 落址与冲突规避
 *
 * 算法分三层：
 *   1) 纯函数落址  tile = TB + 2 + (row&7)*62 + 2*store_col
 *      store_col 只在「本列别的行已引用同一 tile」时翻 col^16 半区。
 *   2) 旧实现的三类实测检测（2026-11-13 / 2026-12-05 定案）：
 *      · grid_tile_vram_blank      — VRAM 里已有内容 = 游戏预载图形，不得覆盖（麻痹椭圆）
 *      · grid_tile_is_other_col_natural — 不得抢其它 (band,col) 的本征槽（BUG-3/9/背包）
 *      以及 find_free 迁址搜索。
 *   3) 跨窗口占用：InitTextPrinter 入口登记活跃窗口（win/tileData/tilemap），
 *      Resolve 扫描「同 tileData」的所有窗口 tilemap，补上原实现只看本窗的盲区。
 *
 * 注册表落 EWRAM 0x0203FC00，禁止 .bss（链接脚本无 RAM 段）。地址依据：
 * 全工作区 63,501 帧 ram.bin 实测 0x0203FC00..0x0203FDFF 恒零；0x0203FFxx
 * 是游戏/引擎数据区，0x0203E000/F100 是诊断区，均不占用。
 * ===================================================================================== */
#include "game.h"
#include "text_grid.h"
#include "text_tile.h"

/* =====================================================================
 * §1 活跃窗口注册表（16 槽，满了覆盖 stamp 最小 = 最旧）
 * ===================================================================== */
#define TT_SLOT_COUNT 16u
#define TT_MAP_COUNT  (1u + TT_SLOT_COUNT)   /* 0 = 本窗，1..16 = 注册表 */
#define TT_REG_BASE   0x0203FC00u
#define TT_CTR_ADDR   0x0203FD00u

typedef struct {
    uint32_t win;        /* TextPrinter 指针，0 = 空槽 */
    uint32_t tile_data;  /* 模板 +0x0C */
    uint32_t tilemap;    /* 模板 +0x10 */
    uint32_t stamp;      /* 注册序号，越小越旧 */
} TextTileSlot;

#define TT_SLOTS ((volatile TextTileSlot *)(uintptr_t)TT_REG_BASE)
#define TT_CTR   (*(volatile uint32_t *)(uintptr_t)TT_CTR_ADDR)

void TextTile_Register(TextPrinter *win)
{
    const uint8_t *tpl;
    uint32_t w, td, tm, stamp;
    unsigned i, free_i, oldest;

    if (!win)
        return;
    /* 每次 InitTextPrinter 都从行首像素 0 开始（包含 tm0/tm1/tm2 共用游标）。 */
    win_set_u16(win, WIN_LINE_WPX, 0u);
    win_set_u8(win, WIN_PCS_SPACING, 0u);
    tpl = win_template(win);
    if (!tpl)
        return;

    w  = (uint32_t)(uintptr_t)win;
    td = win_u32(tpl, TPL_TILE_DATA);
    tm = win_u32(tpl, TPL_TILEMAP);

    stamp = TT_CTR + 1u;
    if (stamp == 0u)
        stamp = 1u;
    TT_CTR = stamp;

    free_i = TT_SLOT_COUNT;
    oldest = 0u;
    for (i = 0u; i < TT_SLOT_COUNT; ++i) {
        if (TT_SLOTS[i].win == w) {
            TT_SLOTS[i].tile_data = td;
            TT_SLOTS[i].tilemap   = tm;
            TT_SLOTS[i].stamp     = stamp;
            return;
        }
        if (TT_SLOTS[i].win == 0u && free_i == TT_SLOT_COUNT)
            free_i = i;
        if (TT_SLOTS[i].stamp < TT_SLOTS[oldest].stamp)
            oldest = i;
    }
    if (free_i == TT_SLOT_COUNT)
        free_i = oldest;
    TT_SLOTS[free_i].win       = w;
    TT_SLOTS[free_i].tile_data = td;
    TT_SLOTS[free_i].tilemap   = tm;
    TT_SLOTS[free_i].stamp     = stamp;
}

/* =====================================================================
 * §2 基础：行 / 列 / tilemap / 本窗基址
 * ===================================================================== */
static unsigned grid_row(TextPrinter *win)
{
    return ((unsigned)win_u8(win, WIN_CURSOR_Y)
            + (unsigned)win_u8(win, WIN_CURSOR_TILE_Y)) >> 1;
}

/* 光标所在 tilemap 行（与 UpdateTilemap 同口径）。 */
static unsigned grid_cursor_ty(TextPrinter *win)
{
    return (unsigned)win_u8(win, WIN_CURSOR_Y)
         + (unsigned)win_u8(win, WIN_CURSOR_TILE_Y);
}

static uint16_t grid_tilemap_entry(const uint16_t *map, unsigned x, unsigned y)
{
    return (uint16_t)(map[y * GRID_TILEMAP_W + x] & 0x3FFu);
}

/* 本窗字库基址（与 grid_setup 同一口径：tpl+0x0C 或 tm2 缓冲）。 */
static uint32_t grid_tile_base(TextPrinter *win)
{
    const uint8_t *tpl = win_template(win);

    if (win_u8(win, WIN_TEXTMODE) == 2u
        || (tpl != 0 && win_u32(tpl, TPL_TILEMAP) == 0u))
        return win_u32(win, WIN_TILE_DATA);
    return tpl ? win_u32(tpl, TPL_TILE_DATA) : 0u;
}

/* 指针是否在 GBA 可读写 RAM/VRAM 区间（注册表被意外改写时的兜底）。 */
static int tt_ptr_ok(uint32_t p)
{
    return (p >= 0x02000000u && p < 0x02040000u)
        || (p >= 0x03000000u && p < 0x03008000u)
        || (p >= 0x06000000u && p < 0x06018000u);
}

/* 取第 i 个 tilemap：i=0 本窗；i>=1 为注册表槽。
 * 只有 tileData 与当前窗口相同、且登记的窗口仍持有该模板时才采用；
 * own=1 仅本窗（注册表里的格不可能是「本格」）。 */
static const uint16_t *tt_map_at(TextPrinter *win, uint32_t base,
                                 unsigned i, unsigned *own)
{
    if (i == 0u) {
        const uint8_t *tpl = win_template(win);

        *own = 1u;
        if (!tpl)
            return 0;
        return (const uint16_t *)(uintptr_t)win_u32(tpl, TPL_TILEMAP);
    }

    {
        volatile TextTileSlot *s = &TT_SLOTS[i - 1u];
        const uint8_t *tpl;
        uint32_t w = (uint32_t)(uintptr_t)win;
        uint32_t tm = s->tilemap;

        *own = 0u;
        if (s->win == 0u || s->win == w || s->tile_data != base)
            return 0;
        if (!tt_ptr_ok(s->win) || !tt_ptr_ok(tm))
            return 0;
        /* win 结构可能被复用：模板字段变了就视为失效。 */
        tpl = win_template((TextPrinter *)(uintptr_t)s->win);
        if (!tpl
            || win_u32(tpl, TPL_TILE_DATA) != s->tile_data
            || win_u32(tpl, TPL_TILEMAP) != tm)
            return 0;
        return (const uint16_t *)(uintptr_t)tm;
    }
}

/* =====================================================================
 * §3 纯函数落址 + 按需翻半区
 * ===================================================================== */
/* 本格自己的两个表项（上/下 tile 行）；这两项不算「别人在用」。 */
static int grid_cell_own(TextPrinter *win, unsigned col, unsigned x, unsigned y)
{
    unsigned ty = grid_cursor_ty(win);

    if (x != col)
        return 0;
    return y == ty || y == ty + 1u;
}

static int grid_col_claims_tile(TextPrinter *win, unsigned row,
                                unsigned col, uint16_t t0)
{
    const uint8_t *tpl = win_template(win);
    const uint16_t *map;
    unsigned y;
    unsigned band = row & (GRID_SEG_COUNT - 1u);

    if (!tpl || col >= GRID_TILEMAP_W)
        return 0;
    map = (const uint16_t *)(const void *)(uintptr_t)win_u32(tpl, TPL_TILEMAP);
    if (!map)
        return 0;
    for (y = 0u; y < GRID_TILEMAP_W; ++y) {
        unsigned v;

        if (((y >> 1) & (GRID_SEG_COUNT - 1u)) != band)
            continue;
        if (grid_cell_own(win, col, col, y))
            continue;
        v = grid_tilemap_entry(map, col, y);
        if (v == t0 || v == (unsigned)t0 + 1u)
            return 1;
    }
    return 0;
}

static uint16_t grid_tile_of(TextPrinter *win, unsigned band, unsigned col)
{
    return (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + 2u
                      + band * GRID_SEG_TILES + 2u * col);
}

/* ARCH: 根因=text_tile.c 12px 字跨两列时只检查/翻转首列，第二列(t0+2)落进其它行同 band 的 tile 槽被后写覆盖；已修根因=按 ncols 整段检查占槽并统一翻半区 */
static int grid_span_claims_tile(TextPrinter *win, unsigned row, unsigned col,
                                 unsigned ncols)
{
    unsigned band = row & (GRID_SEG_COUNT - 1u);
    unsigned c;

    for (c = 0u; c < ncols; ++c) {
        unsigned cc = col + c;

        if (cc >= GRID_COLS_PER_SEG)
            return 1;
        if (grid_col_claims_tile(win, row, cc,
                                 grid_tile_of(win, band, cc)))
            return 1;
    }
    return 0;
}

static unsigned grid_store_col_n(TextPrinter *win, unsigned row, unsigned col,
                                 unsigned ncols)
{
    if (!grid_span_claims_tile(win, row, col, ncols))
        return col;
    if (!grid_span_claims_tile(win, row, col ^ 16u, ncols))
        return col ^ 16u;
    return col;
}

static unsigned grid_store_col(TextPrinter *win, unsigned row, unsigned col)
{
    return grid_store_col_n(win, row, col, 1u);
}

static uint16_t grid_tile_cols(TextPrinter *win, unsigned col, unsigned ncols)
{
    unsigned row = grid_row(win);

    return (uint16_t)((unsigned)win_u16(win, WIN_TILE_BASE) + 2u
            + (row & (GRID_SEG_COUNT - 1u)) * GRID_SEG_TILES
            + 2u * grid_store_col_n(win, row, col, ncols));
}

static uint16_t grid_tile(TextPrinter *win, unsigned col)
{
    return grid_tile_cols(win, col, 1u);
}

/* =====================================================================
 * §5 占用 / 判空 / 本格复用
 * ===================================================================== */
/* 收集「本窗 + 所有同 tileData 注册窗」已占用的 tile（本窗排除本格自身）。
 * 返回 1 表示 t0/t0+1 已被别人引用。 */
static int grid_tile_taken(TextPrinter *win, unsigned col,
                           uint16_t t0, uint32_t *used)
{
    uint32_t base = grid_tile_base(win);
    unsigned i, x, y;

    for (i = 0u; i < GRID_TILE_BITS / 32u; ++i)
        used[i] = 0u;

    for (i = 0u; i < TT_MAP_COUNT; ++i) {
        const uint16_t *map;
        unsigned own;

        map = tt_map_at(win, base, i, &own);
        if (!map)
            continue;
        for (y = 0u; y < GRID_TILEMAP_W; ++y) {
            for (x = 0u; x < GRID_TILEMAP_W; ++x) {
                unsigned v;

                if (own && grid_cell_own(win, col, x, y))
                    continue;
                v = grid_tilemap_entry(map, x, y);
                if (v < GRID_TILE_BITS)
                    used[v >> 5] |= 1u << (v & 31u);
            }
        }
    }
    if (t0 >= GRID_TILE_BITS)
        return 0;
    if (used[t0 >> 5] & (1u << (t0 & 31u)))
        return 1;
    if ((unsigned)t0 + 1u < GRID_TILE_BITS &&
        (used[((unsigned)t0 + 1u) >> 5] & (1u << (((unsigned)t0 + 1u) & 31u))))
        return 1;
    return 0;
}

static int grid_tile_free(const uint32_t *used, unsigned n)
{
    if (n + 1u >= GRID_TILE_LIMIT || n + 1u >= GRID_TILE_BITS)
        return 0;
    if (used[n >> 5] & (1u << (n & 31u)))
        return 0;
    if (used[(n + 1u) >> 5] & (1u << ((n + 1u) & 31u)))
        return 0;
    return 1;
}

/* VRAM 里这一对 tile 是否全空（防覆盖游戏预载图形）。 */
static int grid_tile_vram_blank(uint32_t base, unsigned n)
{
    const volatile uint32_t *p =
        (const volatile uint32_t *)(uintptr_t)(base + 32u * n);
    unsigned i;

    for (i = 0u; i < 8u; ++i) {
        if (p[i] != 0u)
            return 0;
    }
    return 1;
}

/* 本格 tilemap 的两个表项是否已经指向 n（本格上次写的，可原地重用）。 */
static int grid_cell_points_to(TextPrinter *win, unsigned col, unsigned n)
{
    const uint8_t *tpl = win_template(win);
    const uint16_t *map;
    unsigned ty;

    if (!tpl)
        return 0;
    map = (const uint16_t *)(const void *)(uintptr_t)win_u32(tpl, TPL_TILEMAP);
    if (!map || col >= GRID_TILEMAP_W)
        return 0;
    ty = grid_cursor_ty(win);
    if (ty + 1u >= GRID_TILEMAP_W)
        return 0;
    if (grid_tilemap_entry(map, col, ty) != n)
        return 0;
    if (grid_tilemap_entry(map, col, ty + 1u) != n + 1u)
        return 0;
    return 1;
}

/* =====================================================================
 * §6 本征槽保护 + 空闲对搜索
 * ===================================================================== */
/* n 是否为任一 band 里「别的列」的纯函数本征 tile。 */
static int grid_tile_is_other_col_natural(TextPrinter *win, unsigned n,
                                          unsigned except_col)
{
    uint16_t tb = win_u16(win, WIN_TILE_BASE);
    unsigned arena = (unsigned)tb + 2u;
    unsigned off, band, rem, nat_col, cur_band;

    if (n < arena || n + 1u >= GRID_TILE_LIMIT)
        return 0;
    off = n - arena;
    if ((off & 1u) != 0u)
        return 0;
    if (off >= GRID_SEG_COUNT * GRID_SEG_TILES)
        return 0;
    /* 62 非整幂：用减代除，避免链入 __aeabi_uidiv */
    band = 0u;
    rem = off;
    while (rem >= GRID_SEG_TILES) {
        rem -= GRID_SEG_TILES;
        band++;
    }
    nat_col = rem >> 1;
    if (nat_col >= GRID_COLS_PER_SEG)
        return 0;
    cur_band = grid_row(win) & (GRID_SEG_COUNT - 1u);
    if (band == cur_band
        && nat_col == grid_store_col(win, grid_row(win), except_col))
        return 0;                    /* 本格本征，允许 */
    return 1;
}

/* 在 used 位图里找一对空闲 tile（不抢其它列本征、优先 VRAM 空白）。 */
static uint16_t grid_tile_find_free(TextPrinter *win, unsigned col,
                                    const uint32_t *used)
{
    unsigned n;
    uint32_t base = grid_tile_base(win);

    for (n = (unsigned)win_u16(win, WIN_TILE_BASE) + 2u; n < GRID_TILE_LIMIT;
         n += 2u) {
        if (!grid_tile_free(used, n))
            continue;
        if (grid_tile_is_other_col_natural(win, n, col))
            continue;
        if (grid_cell_points_to(win, col, n))
            return (uint16_t)n;
        if (grid_tile_vram_blank(base, n))
            return (uint16_t)n;
    }
    return 0xFFFFu;
}

/* =====================================================================
 * §8 注入式落址（由界面 hook 开启；引擎不认识窗口/场景）
 * ===================================================================== */
#define TT_INJECT ((volatile TextTileInject *)(uintptr_t)TT_INJECT_BASE)

void TextTile_InjectBegin(uint16_t col0, uint16_t col_mask, uint16_t row_base,
                          uint16_t shared_mask, uint16_t shared_base)
{
    volatile TextTileInject *j = TT_INJECT;
    unsigned i;

    j->col0        = col0;
    j->col_mask    = col_mask;
    j->row_base    = row_base;
    j->shared_mask = shared_mask;
    j->shared_base = shared_base;
    for (i = 0u; i < 10u; ++i)
        j->reserved[i] = 0u;
    j->magic       = TT_INJECT_MAGIC;      /* 最后写：开启 */
}

void TextTile_InjectEnd(void)
{
    TT_INJECT->magic = 0u;
}

int TextTile_InjectActive(void)
{
    return TT_INJECT->magic == TT_INJECT_MAGIC;
}

/* 掩码里第 rel 位之前有几个 1（= 该列是第几个被选中的列）。
 * rel < 16；用循环逐位累计，不用除法（裸机链接无 __aeabi_uidiv）。 */
static unsigned grid_inject_index(unsigned mask, unsigned rel)
{
    unsigned n = 0u;
    unsigned i;

    for (i = 0u; i < rel; ++i) {
        if (mask & (1u << i))
            ++n;
    }
    return n;
}

/* 注入落址。返回 tile 号；0xFFFF = 该列不在注入范围内（调用方沿用默认）。 */
static uint16_t grid_inject_tile(unsigned col)
{
    volatile TextTileInject *j = TT_INJECT;
    unsigned rel;
    unsigned base;
    unsigned mask;

    /* 段 0：本行 tile 对 */
    rel = col - j->col0;
    if (col >= j->col0 && rel < 16u && (j->col_mask & (1u << rel))) {
        mask = j->col_mask;
        base = j->row_base;
    } else if (j->shared_mask != 0u) {
        /* 段 1：各行共用 */
        rel = col - j->col0;
        if (col < j->col0 || rel >= 16u || !(j->shared_mask & (1u << rel)))
            return 0xFFFFu;
        mask = j->shared_mask;
        base = j->shared_base;
    } else {
        return 0xFFFFu;
    }
    return (uint16_t)(base + grid_inject_index(mask, rel) * 2u);
}

/* =====================================================================
 * §8b tm1 屏幕格 tile 槽分配（2026-12-24，按 round2 方案最小移植）
 *
 * 旧 §9 落址把屏幕行折叠成 band=(row&7) 的 31 列固定池：商店卖出完成帧
 * 钱包(top=1)、对话框第二行(top=17) 与背包隐藏第 8 行(top=16) 同属 band0，
 * 三组窗口列宽 8+13+14 > 31，且 12px 字跨列时只按 col/col^16 翻半区，
 * grid_tile_find_free 找不到槽就回退 t0，直接覆盖钱包的 0x37/0x3b
 * （帧 021 钱包 152833元 花成 ×/1）。这里按屏幕格 (x,y) 持久分配独立
 * tile pair：同一格重绘复用同一 pair（共享列像素合成不变），不同窗口
 * 不同格不再共用折叠后的 band 槽。
 *
 * 槽池 240 对 0x008..0x1E7；表 512×4B 落 EWRAM 0x0203E100（产品构建
 * GRID_DIAG 关闭时该区空置，0x0203FC00 起是本文件窗口注册表）。
 * 分配前扫描已启用 BG 的 tilemap，避开它们引用的 tile（含 BG 地图自身区）。
 * ===================================================================== */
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
        cb = (cnt >> 2) & 3u;
        sb = (cnt >> 8) & 0x1Fu;
        sz = (cnt >> 14) & 3u;
        bytes = (sz == 3u) ? 0x2000u : (sz ? 0x1000u : 0x800u);
        count = bytes >> 1;
        mb = 0x06000000u + sb * 0x800u;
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

    if (g + 1u >= 2048u)
        return 0;
    if (used[g >> 5] & (1u << (g & 31u)))
        return 0;
    if (used[(g + 1u) >> 5] & (1u << ((g + 1u) & 31u)))
        return 0;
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
    if (base != 0x06004000u)
        return 0;
    return cell_tile_reserved(t) || cell_tile_reserved((unsigned)t + 1u);
}

static int cell_pair_blank(uint32_t base, uint16_t t)
{
    const volatile uint32_t *p =
        (const volatile uint32_t *)(uintptr_t)(base + 32u * t);
    unsigned i;

    for (i = 0u; i < 16u; ++i)
        if (p[i] != 0u)
            return 0;
    return 1;
}

uint16_t TextTile_Cell(TextPrinter *win, unsigned x, unsigned y)
{
    const uint8_t *tpl = win_template(win);
    const uint16_t *map;
    uint32_t base;
    volatile uint32_t *k = (volatile uint32_t *)(uintptr_t)CELL_KEY_BASE;
    unsigned wl = ((unsigned)(uintptr_t)win >> 2) & 0xFFFFFu;
    unsigned key = ((wl << 10) | ((x & 31u) << 5) | (y & 31u)) + 1u;
    unsigned pass, i, j;
    int have_used = 0;
    uint32_t bg_used[64];

    if (!tpl)
        return 0xFFFFu;
    base = win_u32(tpl, TPL_TILE_DATA);
    if (base == 0u)
        return 0xFFFFu;
    map = (const uint16_t *)(uintptr_t)win_u32(tpl, TPL_TILEMAP);

    for (pass = 0u; pass < 3u; ++pass) {
        j = (key * 2654435761u) >> 23;
        for (i = 0u; i < CELL_TABLE_N; ++i) {
            if (j < CELL_PAIRS) {
                unsigned v = k[j], owned = (v != 0u), t = cell_pair_tile(j);

                if ((v & CELL_KMASK) == key)
                    return t;
                if (v == 0u || v == CELL_OWNED) {
                    if (!have_used) {
                        cell_bg_used(bg_used);
                        have_used = 1;
                    }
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

            for (i = 0u; i < 32u; ++i)
                used[i] = 0u;
            for (yy = 0u; yy < 20u; ++yy)
                for (xx = 0u; xx < 32u; ++xx) {
                    unsigned e = map[yy * 32u + xx] & 0x3FFu;

                    used[e >> 5] |= 1u << (e & 31u);
                }
            for (i = 0u; i < CELL_PAIRS; ++i) {
                unsigned v = k[i], t;

                if ((v & CELL_KMASK) == 0u)
                    continue;
                t = cell_pair_tile(i);
                if (!(used[t >> 5] & (1u << (t & 31u)))
                    && !(used[(t + 1u) >> 5] & (1u << ((t + 1u) & 31u))))
                    k[i] = CELL_OWNED;
            }
        } else if (pass == 1u) {
            for (i = 0u; i < CELL_PAIRS; ++i)
                if (k[i] != 0u)
                    k[i] = CELL_OWNED;
        }
    }
    if (!have_used)
        cell_bg_used(bg_used);
    for (i = 0u; i < CELL_PAIRS; ++i) {
        unsigned v = k[i], t = cell_pair_tile(i);

        if ((v == 0u || v == CELL_OWNED)
            && cell_pair_free(bg_used, base, t)
            && !cell_pair_reserved(base, t)
            && (v == CELL_OWNED || base != 0x06004000u
                || cell_pair_blank(base, t))) {
            k[i] = key | CELL_OWNED;
            return t;
        }
    }
    for (i = 0u; i < CELL_PAIRS; ++i) {
        unsigned v = k[i], t = cell_pair_tile(i);

        if (v == CELL_OWNED
            && cell_pair_free(bg_used, base, t)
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

/* =====================================================================
 * §9 导出：解析本字真正要写的 tile
 * ===================================================================== */
uint16_t TextTile_Resolve(TextPrinter *win, unsigned col, unsigned ncols)
{
    uint32_t used[GRID_TILE_BITS / 32u];
    uint16_t t0;
    uint16_t alt;
    uint32_t base;

    /* 注入式落址：仅 tm1 非缓冲窗口；由界面 hook 开关，引擎不加场景判断。
     * ncols>1（12px 跨列）时首列仍是本字左缘，同样按注入公式取号。 */
    if (TextTile_InjectActive()
        && win_u8(win, WIN_TEXTMODE) == 1u
        && win_u32(win_template(win), TPL_TILEMAP) != 0u) {
        uint16_t it = grid_inject_tile(col);

        if (it == 0xFFFFu)
            return grid_tile(win, col);   /* 行外列：维持旧行为（推进/不写由上层判） */
        return it;
    }

    t0 = grid_tile_cols(win, col, ncols);
    /* ncols>1（12px 跨列 / phase=4 共享列）不迁移：共享列左 4px 属于前一个字。 */
    if (ncols != 1u || win_u8(win, WIN_TEXTMODE) == 2u)
        return t0;

    base = grid_tile_base(win);
    if (grid_cell_points_to(win, col, t0))
        return t0;                       /* 本格自己的旧 tile，可重用 */
    if (!grid_tile_taken(win, col, t0, used) && grid_tile_vram_blank(base, t0))
        return t0;
    alt = grid_tile_find_free(win, col, used);
    return (alt != 0xFFFFu) ? alt : t0;  /* 整段都满：退回纯函数 tile */
}
