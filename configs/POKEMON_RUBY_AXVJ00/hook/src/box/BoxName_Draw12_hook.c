/* =============================================================================
 * BoxName_Draw12_hook.c — PC 盒子名绿条：单字节 8px 字形 → 12px 中文
 * -----------------------------------------------------------------------------
 * 游戏侧链路（JP AXVJ，2026-12-13 GDB 实测）：
 *   0x08096CA0 DrawBoxName(boxId)
 *     → StringCopyPad(0x020020C0, gPokemonStorage.boxNames[boxId],
 *                      fill=0x00, width=8)            ; 名字先拷到 8B 缓冲
 *     → 0x08096D90  bl 0x080925BC(name, dest, 0, 0, 0x020004FA)
 *   0x080925BC 把名字按 4 字节一组送 0x08092478；
 *   0x08092478 从 8px 单字节字形表 0x081B6D2C 取字形写进 dest：
 *     dest = 0x020002FA（sprite 37，32x16 = 4 列 × 2 行 tile）
 *     第二组 dest + 0x100（sprite 38）
 *   布局：tile = col*32 + row*0x80（row 0/1），col>=4 进第二个 sprite。
 *   → 该渲染器只认单字节字形，F7 00 hi lo 中文会被拆成 4 个单字节字形。
 *
 * 本钩替换两条 bl（见 patches/pcbox_boxname.asm）：
 *   · 初始绘制 0x08096D90（DrawBoxName 内）；
 *   · 切盒/滑动重绘 0x08096F28（0x08096E50 内），否则 R/L 切盒会重画回日文。
 *   其余仍由游戏自己的 DrawBoxName 负责 sprite / 位置 / 调色板 / 计数；
 *   · 名字条内容改成 F7 中文「箱子N」，12px 字形取自项目字库 0x08A00000，
 *     每个字 16px 槽（TL/BL/TR/BR 四片）写进 sprite 的 row0/row1；
 *   · 数字仍调原版 0x08092478 画，外观与原版一致；
 *   · 非「ボックスN」的自定义盒子名原样交回 0x080925BC。
 *
 * ARCH: 根因=0x08092478 只认 8px 单字节字形表，汉字 12px 需 16px 槽；
 *       本函数一次接管名字条 tile 缓冲（0x020002FA 起 0x200B）的写入，
 *       清 0 是「写满整块文字区」的一部分，不是绘制后的补偿清理。
 * 不进 PrintNextChar，不改 8px 字形表，不改 sprite/OAM。
 * ============================================================================= */
#include "game.h"

typedef unsigned char u8;
typedef unsigned int u32;

#define FONT_CHS ((const u8 *)ADDR_FONT_CHS_NORMAL)

/* 原版名字渲染：0x080925BC(name, dest, pal, arg3, scratch) */
typedef void (*JpNameFn)(const u8 *name, u8 *dest, u32 pal, u32 arg3, u32 scratch);
#define JP_DRAW_NAME ((JpNameFn)(ADDR_BOX_DRAW_NAME_JP | 1u))

/* 原版 8px 单字节字形渲染：
 *   0x08092478(text, dest, pal, rowOff, fg, scratch)
 *   game 调用：pal=0, rowOff=0x80, fg=0, scratch=0x020004FA */
typedef void (*JpRenderFn)(const u8 *text, u8 *dest, u32 pal, u32 row_off,
                           u32 fg, u8 *scratch);
#define JP_RENDER ((JpRenderFn)(ADDR_BOX_RENDER_GLYPH_JP | 1u))
#define RENDER_SCRATCH ((u8 *)0x020004FAu)

static const u8 kBoxPrefix[4] = {0x9A, 0xA0, 0x58, 0x5D};   /* ボックス */

/* 32x16 sprite 的 tile 布局：4 列/行，row1 = +0x80；col>=4 进第二个 sprite */
static u8 *tile_at(u8 *base, unsigned row, unsigned col)
{
    if (col < 4u)
        return base + col * 32u + row * 0x80u;
    return base + 0x100u + (col - 4u) * 32u + row * 0x80u;
}

static void set_px(u8 *base, unsigned row, unsigned col,
                   unsigned x, unsigned y, u8 v)
{
    u8 *t = tile_at(base, row, col);
    unsigned o = y * 4u + (x >> 1);

    if (x & 1u)
        t[o] = (u8)((t[o] & 0x0Fu) | (u8)(v << 4));
    else
        t[o] = (u8)((t[o] & 0xF0u) | (v & 0x0Fu));
}

/* 字库槽 128B：TL(0) BL(32) TR(64) BR(96)，4bpp 低半字节 = 左像素，
 * 墨迹 0/15/14（14 = 阴影）。绿条调色板 index 5 = 黑，14 = 浅灰，
 * 所以 14 映射成 5，保持原版「白字黑边」观感。 */
static void draw_chs(u8 *base, unsigned px, unsigned slot)
{
    const u8 *g = FONT_CHS + slot * 128u;
    unsigned sx, sy;
    unsigned phase = px & 7u;
    unsigned col0 = px >> 3;

    for (sy = 0u; sy < 16u; ++sy) {
        for (sx = 0u; sx < 12u; ++sx) {
            unsigned ti = (sy < 8u) ? ((sx >= 8u) ? 2u : 0u)
                                    : ((sx >= 8u) ? 3u : 1u);
            u8 b = g[ti * 32u + (sy & 7u) * 4u + ((sx & 7u) >> 1)];
            u8 v = (sx & 1u) ? (u8)(b >> 4) : (u8)(b & 0x0Fu);
            unsigned dx, col;

            if (!v)
                continue;
            if (v == 14u)
                v = 5u;
            dx = phase + sx;
            col = col0 + (dx >> 3);
            if (col > 7u)
                continue;
            set_px(base, sy >> 3, col, dx & 7u, sy & 7u, v);
        }
    }
}

/* 与 include/text_grid.h::GRID_LEAD_ADJUST 同口径（0x1B 起的 lead 再减 1）。 */
static unsigned lead_adjust(unsigned h)
{
    return h - 1u - ((h >= 6u) ? 1u : 0u) - ((h >= 0x1Bu) ? 1u : 0u);
}

/* 从「ボックス」后面的 PCS 数字（0xA1..0xAA）取盒号；最多 2 位。
 * 数字后必须是 0x00（StringCopyPad 填充）或 0xFF；否则是自定义盒名，
 * 整体交回原版渲染，避免只显示「箱子N」而丢掉后面的字符。 */
static unsigned parse_digits(const u8 *name, u8 *out)
{
    unsigned n = 0u;
    unsigned i = 4u;

    while (i < 8u && n < 2u) {
        u8 b = name[i];

        if (b < 0xA1u || b > 0xAAu)
            break;
        out[n++] = b;
        ++i;
    }
    if (i >= 8u)
        return 0u;
    if (name[i] != 0x00u && name[i] != 0xFFu)
        return 0u;
    return n;
}

void BoxName_Draw12_C(const u8 *name, u8 *dest)
{
    static const u8 ch_xiang[4] = {0xF7u, 0x00u, 0x0Eu, 0x11u};  /* 箱 */
    static const u8 ch_zi[4]    = {0xF7u, 0x00u, 0x11u, 0x0Bu};  /* 子 */
    u8 digits[2];
    unsigned nd, i, px;

    for (i = 0u; i < 4u; ++i) {
        if (name[i] != kBoxPrefix[i]) {
            JP_DRAW_NAME(name, dest, 0u, 0u, (u32)RENDER_SCRATCH);
            return;
        }
    }
    nd = parse_digits(name, digits);
    if (nd == 0u) {
        JP_DRAW_NAME(name, dest, 0u, 0u, (u32)RENDER_SCRATCH);
        return;
    }

    for (i = 0u; i < 0x200u; ++i)
        dest[i] = 0u;

    draw_chs(dest, 0u,
             (lead_adjust(ch_xiang[2]) << 8) | ch_xiang[3]);
    draw_chs(dest, 12u,
             (lead_adjust(ch_zi[2]) << 8) | ch_zi[3]);

    px = 24u;
    for (i = 0u; i < nd; ++i) {
        u8 db[2];

        db[0] = digits[i];
        db[1] = 0xFFu;
        JP_RENDER(db, tile_at(dest, 0u, px >> 3), 0u, 0x80u, 0u, RENDER_SCRATCH);
        px += 8u;
    }
}
