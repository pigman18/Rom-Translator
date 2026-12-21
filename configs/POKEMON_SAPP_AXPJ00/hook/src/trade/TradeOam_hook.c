/* TradeOam_hook.c — Trade Center 选宠页 OAM 文本（2026-12-14）
 *
 * 日版界面（反汇编）：0x08047DAC 是主消息窗的 TextWindow_DrawStdFrame 路径；
 * 选宠页的 "やめる / ポケモンを えらんで ください" 不走这条路径。
 * 它们在 0x0804806C（sub_804ACD8，pokeruby src/trade.c 中的 OAM 文本）
 * 中按 4 个单字节 8px 字符为一组写进 32x16 的 OAM tile buffer。
 * 该原函数只认识单字节字符，直接把它指向 F7 译文会把 F7 的 4 个字节
 * 当四个独立字符，显示成残字。
 *
 * 这里只接管 F7 译文与已登记预设训练家名：
 *   1) 用已有文本引擎（Text_InitWindowAndPrintText + 临时窗口）按 textMode 2
 *      把 12px 中文绘到 gTileBuffer，每个 8px 列是「上 tile + 下 tile」；
 *   2) 再按 0x0804806C 原调用方期望的布局，把每 4 列排成一个 32x16 OBJ 块
 *      （上排 4 个 8x8 tile + 下排 4 个）。
 * 不改共享字库、不写存档、不修改 OAM 属性。非 F7 且不是预设名的串返回 0，
 * 由入口跳板原样执行原函数，行为不变。
 */
#include <stdint.h>
#include "game.h"

#define TRADE_TPL_SOURCE   ADDR_TRADE_TPL_SOURCE  /* 运行时 win->template（0x02017004） */
#define TRADE_TILE_SCRATCH 0x02039360u  /* pokeruby gTileBuffer，0x400 B */
#define TRADE_SCRATCH_LONG  0x0201DD00u /* TradeEwramStruct.filler_0dd00（0x1300B） */
#define TEXT_INIT_PRINT    (ADDR_TEXT_INIT_PRINT | 1u)  /* Text_InitWindowAndPrintText（|1） */
#define CHS_FONT_NORMAL    ADDR_FONT_CHS_NORMAL

typedef void (*TradeTextInitPrintFn)(void *win, const uint8_t *text,
                                     uint16_t tile_start_offset,
                                     uint8_t left, uint8_t top);
extern const uint8_t *TrainerName_ForDisplayText(const uint8_t *p);

/* 日版 OAM 标签表第一项 0x081E0124「やめる」没被抽取器收进 texts.json，
 * 流水线没有译它；这里按原文精确命中，给出同一份「取消」译文。
 * F7 00 0B 21 = 取，F7 00 0E 28 = 消（与 translate.build.json 的 取消 一致）。 */
static const uint8_t s_trade_cancel_cn[] = {
    0xF7, 0x00, 0x0B, 0x21, 0xF7, 0x00, 0x0E, 0x28, 0xFF
};

extern unsigned TradeMonName_ReplaceInto(const uint8_t *src, uint8_t *dst,
                                        unsigned cap);

/* 交换确认页底部不是纯 F7 串：它由「原生昵称 + 0x00 空格 + 原生昵称 +
 * 已译 F7 提示」拼接（实测 076.ram.bin 的 OAM 入口抓串）。把原生名字段
 * 逐段走现有 JP→CN 名字表（TradeMonName_ReplaceInto），拼成纯 F7 串
 * 后交给同一个文本引擎；不认识的字段返回 0，仍按原路回落。 */
static int TradeOam_MixedToCn(const uint8_t *src, uint8_t *dst, unsigned cap)
{
    unsigned i = 0u, o = 0u;
    int converted = 0;

    while (i < 96u) {
        uint8_t c = src[i];

        if (c == 0xFFu) {
            if (o >= cap)
                return 0;
            dst[o] = 0xFFu;
            return converted;
        }
        if (c == 0xF7u) {
            do {
                if (o >= cap)
                    return 0;
                dst[o++] = src[i];
            } while (src[i++] != 0xFFu);
            return converted;
        }
        if (c == 0x00u || c == 0x20u) {
            if (o >= cap)
                return 0;
            dst[o++] = c;
            ++i;
            continue;
        }
        {
            unsigned st = i, len;
            uint8_t word[32];
            unsigned k;

            while (i < 96u && src[i] != 0x00u && src[i] != 0xF7u
                   && src[i] != 0xFFu)
                ++i;
            len = i - st;
            if (len == 0u || len > sizeof(word) - 1u)
                return 0;
            for (k = 0u; k < len; ++k)
                word[k] = src[st + k];
            word[len] = 0xFFu;
            if (!TradeMonName_ReplaceInto(word, dst + o, cap - o))
                return 0;
            while (o < cap && dst[o] != 0xFFu)
                ++o;
            if (o >= cap)
                return 0;
            converted = 1;
        }
    }
    return 0;
}

static unsigned TradeOam_CountWidth(const uint8_t *text, unsigned *max_cols)
{
    unsigned i = 0u;
    unsigned w = 0u;

    for (;;) {
        uint8_t c;
        if (i >= 64u)
            return 0u;
        c = text[i];
        if (c == 0xFFu)
            break;
        if (c == 0xF7u) {
            if (i + 3u >= 64u || text[i + 1u] != 0u)
                return 0u;
            w += 12u;                 /* CHS_GLYPH_ADVANCE_PX (font 3) */
            i += 4u;
        } else if (c == 0xFCu) {
            if (i + 1u >= 64u)
                return 0u;
            /* No FC in the four trade labels; keep unknown controls out. */
            return 0u;
        } else if (c >= 0xF9u) {
            return 0u;
        } else {
            w += 8u;                 /* native JP/ASCII glyph */
            ++i;
        }
        if (w > 192u)
            return 0u;
    }
    *max_cols = (w + 7u) >> 3;
    return w;
}

/* text_draw.c 的 grid_emit_tm2 只回写列内偏移 24..63（y=6..15），
 * 这是 Small 字体（pad=6）的历史布局；Normal 12px 的 CHS 墨迹从 y=2 开始，
 * y=2..5 会被留在局部 p0/p1 里、没写进 win[0x20]。共享引擎不改，
 * 这里按同一 128B Normal 字模把顶部 4 行回填到刚生成好的 gTileBuffer 列。 */
static void TradeOam_PutPx(uint8_t *scratch, unsigned x, unsigned y, uint8_t v)
{
    unsigned off = (y >= 8u ? 32u : 0u) + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t *p = scratch + (x >> 3) * 64u;
    uint8_t b = p[off];

    if (x & 1u)
        p[off] = (uint8_t)((b & 0x0Fu) | (uint8_t)(v << 4));
    else
        p[off] = (uint8_t)((b & 0xF0u) | (v & 0x0Fu));
}

static uint8_t TradeOam_GlyphPx(const uint8_t *g, unsigned x, unsigned y)
{
    unsigned tile = (x >> 3) * 2u + (y >> 3);
    unsigned off = tile * 32u + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = g[off];

    return (x & 1u) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0x0Fu);
}

static void TradeOam_FixNormalTop(uint8_t *scratch, const uint8_t *text)
{
    unsigned i = 0u, x = 0u;

    while (i < 64u) {
        uint8_t c = text[i];
        if (c == 0xFFu)
            break;
        if (c == 0xF7u && i + 3u < 64u && text[i + 1u] == 0u) {
            uint8_t hi = text[i + 2u];
            unsigned gidx = (unsigned)(hi - 1u
                - (hi >= 6u ? 1u : 0u)
                - (hi >= 0x1Bu ? 1u : 0u)) * 256u + text[i + 3u];
            const uint8_t *g = (const uint8_t *)(uintptr_t)(
                CHS_FONT_NORMAL + gidx * 128u);
            unsigned sx, ty;

            for (ty = 2u; ty <= 5u; ++ty)
                for (sx = 0u; sx < 12u; ++sx) {
                    uint8_t px = TradeOam_GlyphPx(g, sx, ty);
                        if (px != 0u && x + sx < 192u)
                        TradeOam_PutPx(scratch, x + sx, ty,
                                       px == 14u ? 14u : 15u);
                }
            x += 12u;
            i += 4u;
        } else if (c == 0xFCu) {
            break;                  /* only pure-F7 OAM labels take this path */
        } else {
            x += 8u;
            ++i;
        }
    }
}

int TradeOam_RenderCn(const uint8_t *src, uint8_t *dest, unsigned size)
{
    const uint8_t *text = src;
    uint8_t mixed[96];
    unsigned width, cols, blocks, c, i;
    uint8_t tpl[24];
    uint8_t win[0x30];
    uint8_t *scratch = (uint8_t *)(uintptr_t)TRADE_TILE_SCRATCH;
    unsigned char *tp;

    (void)size;
    if (!src || !dest)
        return 0;

    if (src[0] == 0x24u && src[1] == 0x22u && src[2] == 0x29u
        && src[3] == 0xFFu) {
        text = s_trade_cancel_cn;
    } else if (src[0] != 0xF7u || src[1] != 0u) {
        if (TradeOam_MixedToCn(src, mixed, sizeof(mixed))) {
            text = mixed;
        } else {
            const uint8_t *mapped = TrainerName_ForDisplayText(src);
            if (!mapped)
                return 0;
            text = mapped;
        }
    }

    width = TradeOam_CountWidth(text, &cols);
    if (width == 0u || cols == 0u || cols > 24u)
        return 0;
    blocks = (cols + 3u) >> 2;
    if (blocks * 256u > 0x600u)     /* six 32x16 sprites is the caller cap */
        return 0;
    if (width > 128u) {
        scratch = (uint8_t *)(uintptr_t)TRADE_SCRATCH_LONG;
    }

    tp = (unsigned char *)TRADE_TPL_SOURCE;
    for (i = 0u; i < 24u; ++i)
        tpl[i] = tp[i];
    tpl[5] = 15u;                    /* foreground (origin OAM nibble 15) */
    tpl[6] = 0u;                     /* background */
    tpl[7] = 14u;                    /* shadow (origin OAM nibble 14) */
    tpl[8] = 3u;                     /* 选宠页名单同款 12px 正常中文 */
    tpl[9] = 2u;                     /* textMode 2: direct tile buffer */
    *(uint32_t *)(void *)(tpl + 12) = (uint32_t)(uintptr_t)scratch;
    *(uint32_t *)(void *)(tpl + 16) = 0u;

    for (i = 0u; i < sizeof(win); ++i)
        win[i] = 0u;
    *(uint32_t *)(void *)win = (uint32_t)(uintptr_t)tpl;
    /* 日版 Text_InitWindow 不写 win+0x20；8004E3C 变体才会在 Init 之后赋值。
     * 我们复用普通 init+print 入口，所以进引擎前必须自己挂 tileBuffer。 */
    *(uint32_t *)(void *)(win + 0x20u) = (uint32_t)(uintptr_t)scratch;
    for (i = 0u; i < blocks * 256u; ++i)
        scratch[i] = 0u;

    /* 标准文本引擎；模板已换成 textMode2 + gTileBuffer + OAM 的 15/14 调色。 */
    ((TradeTextInitPrintFn)(uintptr_t)TEXT_INIT_PRINT)(win, text, 0u, 0u, 0u);
    TradeOam_FixNormalTop(scratch, text);

    /* scratch 的每 64B 列 = 32B 上 tile + 32B 下 tile；
     * 原 0x0804806C 的 OAM 布局是每 32x16 块：上排 4 tile 后下排 4 tile。 */
    for (c = 0u; c < blocks * 4u; ++c) {
        unsigned block = c >> 2;
        unsigned col = c & 3u;
        uint8_t *d = dest + block * 256u;
        uint8_t *s = scratch + c * 64u;

        for (i = 0u; i < 32u; i += 4u) {
            /* GBA VRAM 只接受 16/32 位写；底部确认串的 dest 是 0x06011F40。 */
            *(uint32_t *)(void *)(d + col * 32u + i) =
                *(const uint32_t *)(const void *)(s + i);
            *(uint32_t *)(void *)(d + 128u + col * 32u + i) =
                *(const uint32_t *)(const void *)(s + 32u + i);
        }
    }
    return 1;
}

/* 0x080925BC 是共用 8px OAM 渲染器（PC 盒子名等也会调用）。
 * raw-hook 只接管 Trade Center 的 13 个私有 256B 缓冲；范围内未命中
 * 返回 0 → 跳板原样回落，不影响其它界面。 */
int TradeOam_RenderCnRawHook(const uint8_t *src, uint8_t *dest, unsigned size)
{
    uintptr_t a = (uintptr_t)dest;

    if (a < 0x0201D000u || a >= 0x0201DD00u)
        return 0;
    return TradeOam_RenderCn(src, dest, size);
}
