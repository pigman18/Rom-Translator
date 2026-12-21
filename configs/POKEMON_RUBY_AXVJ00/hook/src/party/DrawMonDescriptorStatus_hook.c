/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档97-学习秘传技梦歌仙人掌末字缺块修复与队伍调整场景-20261216: // 状态 tile 区必须在队伍名 tm1 网格 band 之间的空洞：当前 0xAB..0xC9（基址 0xAB/0xB0/0xB5）。
 * 文档97-学习秘传技梦歌仙人掌末字缺块修复与队伍调整场景-20261216: // 不要用 0x1A0（中文 5 字名第 5 行末字下半 tile）、0x1C0 起为 BG2 screen map，也不要贴近 0x163/0x16A band5。
 */
/*
 * DrawMonDescriptorStatus_hook.c — 队伍列表状态描述符中文化（BUG-36/37）
 *
 * ═══ 问题本质 ═══
 * 学习列表右侧的 `おぼえられる！` / `おぼえられない` / `おぼえている` 不是
 * PrintNextChar 的文本串，而是 DrawMonDescriptorStatus（日版 0x08068EB8）
 * 从预渲染描述符表里取 7×2 个 tile 号直接写 BG0 map：
 *   - 美版：tools/pokeruby/src/party_menu.c:1129
 *   - TM/HM 调用：tools/pokeruby/src/pokemon_menu.c:933 sub_808AE8C
 *       egg 或 !CanMonLearnTMHM → 0x9A
 *       pokemon_has_move       → 0xA8
 *       其它                    → 0x8C
 *   - 日版描述符表 0x083506F6，14B/组；组 10=0x8C / 组 11=0x9A / 组 12=0xA8
 *
 *   华丽大赛选宠：JP 0x080F4B68（sub_80F9C00 日版）按 CanMonParticipateInContest
 *   返回值调 DrawMonDescriptorStatus：
 *     retVal 0/3/4（ribbon<rank / 蛋 / 濒死）→ 0x7E「でられません」
 *     retVal 1/2（ribbon>=rank）           → 0x70「でられます」
 *   0x7E/0x70 的 JP 预渲染描述符表同在 0x083506F6（组 18/16，14B/组）。
 *
 * ═══ 本 hook 的边界 ═══
 * - 只接 0x00 / 0x8C / 0x9A / 0xA8 / 0x70 / 0x7E 六个 offset；其它 offset 由 entry.s 重放原函数。
 *   0x00 = 进化石/道具用的「つかえません」描述符（BUG-37）。
 *   0x7E = 华丽大赛不能参加（不能参加，BUG-64）。
 *   0x70 = 华丽大赛可以参加（可以参加，BUG-64）。
 * - 用现有 Small 中文字库（ADDR_FONT_CHS_SMALL）画 4 个 8px 字；
 *   不生成新字模、不改文本引擎、不覆盖原描述符共享 tile。
 * - 文本/指针来自 patches/bug36_learn_status.asm：
 *     0x087FFF00 起 6 个标签指针 + 6×4 个 F7 00 hi lo token（共 120B）。
 *
 * ═══ 绘制几何（实测）═══
 * - 原状态块：BG0 charBase=1（0x06004000），map 0x0600F000；
 *   7 列 × 2 行；原字色 nibble 1=白 / 2=灰。
 * - tile 区（全部 6 个状态共用）：charBase=1 的 0xAB..0xC9（3 组 5 列 ×
 *   2 行，每组上排 5 tile、下排 = 上排 +0x10）。该区位于队伍名 tm1 自然
 *   网格 band2 上限 0xAA 与 band3 下限 0xD3 之间，实测所有队伍布局
 *   （单打/双打名字 x=5/16 及 AdjustX 左移后 col0..21）都不会落到这里。
 *   0x8C → 基 0xAB（上 AB..AF / 下 BB..BF）
 *   0x9A → 基 0xB0（上 B0..B4 / 下 C0..C4）
 *   0xA8 → 基 0xB5（上 B5..B9 / 下 C5..C9）
 *   0x00 → 与 0x8C 共用 0xAB（进化石屏 vs 学习屏不同屏）
 *   0x70 → 与 0x8C 共用 0xAB；0x7E → 与 0x9A 共用 0xB0（选宠屏同时出现
 *     两者时两块分开；选宠屏与学习/进化石屏不同屏，可安全复用）
 *   （2026-12-16：旧块 0x1A0..0x1BE 落在自然 band6 名字网格 0x18D..0x1A2
 *    内，学习 HM01 时左栏 0x8C「可以学习」写 tile 0x1A0 覆盖了梦歌仙人掌
 *    末字「掌」的下半 tile，造成末字缺块；旧选宠块 0x163/0x16A 也贴近
 *    band5 名字上限 0x164。现统一搬到无名字网格的 0xAB..0xC9。）
 * - 每标签 4 字 × 10px = 40px，占 5 列 × 2 行；每列上排 tile 与
 *   下排 tile（= 上排 +0x10）成对写。居中于 7 列块：相对列 1..5（像素 x=8..47）。
 * - Small 字库墨迹 x0..9 / y6..15；只画 15→调色板 1（白），
 *   14（阴影）丢弃：原版状态字是单色白，画灰会糊成重影（2026-12-08 实测）。
 */
#include <stdint.h>
#include "game.h"
#include "text_grid.h"

#define BUG36_DESC_MAP_PTRS \
    ((const uint32_t *)(uintptr_t)ADDR_DESC_MAP_PTRS)
#define BUG36_LABEL_PTRS \
    ((const uint8_t * const *)(uintptr_t)ADDR_BUG36_LABEL_PTRS)

#define BUG36_BG0CNT        (*(volatile uint16_t *)0x04000008u)
#define BUG36_BG_CHAR_BASE  0x06004000u   /* BG0CNT charBase==1 */
#define BUG36_TILE_BASE     0xABu
#define BUG36_TILE_STRIDE   5u            /* 每行 5 tile；下排 = 上排 +0x10 */
#define BUG64_TILE_CAN_ENTER     BUG36_TILE_BASE
#define BUG64_TILE_CANNOT_ENTER  (BUG36_TILE_BASE + BUG36_TILE_STRIDE)
#define BUG36_LABEL_CHARS   4u

static uint8_t dmd_glyph_px(const uint8_t *g, unsigned x, unsigned y)
{
    unsigned tile = (x >> 3) * 2u + (y >> 3);
    unsigned off = tile * 32u + (y & 7u) * 4u + ((x & 7u) >> 1);
    uint8_t b = g[off];
    return (x & 1u) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0x0Fu);
}

static void dmd_pair_set(uint8_t *buf, unsigned x, unsigned y, uint8_t v)
{
    uint8_t *p = buf + (y >> 3) * 32u + (y & 7u) * 4u + (x >> 1);
    if (x & 1u)
        *p = (uint8_t)((*p & 0x0Fu) | (uint8_t)(v << 4));
    else
        *p = (uint8_t)((*p & 0xF0u) | (uint8_t)(v & 0x0Fu));
}

static int dmd_tokens_ok(const uint8_t *tokens)
{
    uint32_t i;

    for (i = 0u; i < BUG36_LABEL_CHARS; ++i)
    {
        const uint8_t *t = tokens + i * 4u;
        uint32_t gidx;

        if (t[0] != 0xF7u || t[1] != 0x00u)
            return 0;
        gidx = (uint32_t)GRID_LEAD_ADJUST(t[2]) * 256u + t[3];
        if (gidx >= GRID_GLYPH_SLOTS)
            return 0;
    }
    return 1;
}

/* ── normal 字号实验（统一渲染器参数：font/pitch/ink/tile_base）──
 * 4 字 × 12px = 48px，7 列（x=4..51），tile 基址 0x1A0，共 14 tile。
 * offset 0 只在进化石队伍列表出现，与学习列表不同屏，可复用块 0。 */
#define DMD_NORMAL_COLS     5u
#define DMD_NORMAL_X0       4u
#define DMD_NORMAL_PITCH    10u
#define DMD_NORMAL_INK_W    10u
#define DMD_NORMAL_INK_TOP  6u
#define DMD_NORMAL_INK_H    10u

static void dmd_draw_normal(volatile uint16_t *map, uint32_t tile_base,
                            const uint8_t *tokens)
{
    uint32_t j, y, x;

    for (j = 0u; j < DMD_NORMAL_COLS; ++j)
    {
        uint8_t colbuf[64];
        volatile uint32_t *dst = (volatile uint32_t *)(uintptr_t)
            (BUG36_BG_CHAR_BASE + (tile_base + j) * 32u);
        volatile uint32_t *dbt = (volatile uint32_t *)(uintptr_t)
            (BUG36_BG_CHAR_BASE + (tile_base + j + 0x10u) * 32u);

        for (y = 0u; y < 64u; ++y)
            colbuf[y] = 0u;

        for (y = DMD_NORMAL_INK_TOP; y < DMD_NORMAL_INK_TOP + DMD_NORMAL_INK_H; ++y)
        {
            for (x = 0u; x < 8u; ++x)
            {
                uint32_t sx = j * 8u + x;
                uint32_t i, gx;
                const uint8_t *g;
                uint8_t v;

                i = 0u;
                gx = sx;
                while (gx >= DMD_NORMAL_PITCH)
                {
                    gx -= DMD_NORMAL_PITCH;
                    i++;
                }
                if (i >= BUG36_LABEL_CHARS || gx >= DMD_NORMAL_INK_W)
                    continue;
                {
                    const uint8_t *t = tokens + i * 4u;
                    uint32_t gidx = (uint32_t)GRID_LEAD_ADJUST(t[2]) * 256u + t[3];
                    if (gidx >= GRID_GLYPH_SLOTS)
                        continue;
                    g = (const uint8_t *)(uintptr_t)
                        (ADDR_FONT_CHS_SMALL + gidx * GRID_GLYPH_BYTES);
                }
                v = dmd_glyph_px(g, gx, y);
                /* 原版状态字实测是单色白（nibble 1），无灰色阴影；
                 * Small 字库的 14=阴影只剩会糊成灰描边（BUG-36 复查）。 */
                if (v == 15u)
                    dmd_pair_set(colbuf, x, y, 1u);
            }
        }

        {
            const uint32_t *src = (const uint32_t *)(const void *)colbuf;
            for (y = 0u; y < 8u; ++y)
                dst[y] = src[y];
            for (y = 0u; y < 8u; ++y)
                dbt[y] = src[8u + y];
        }

        map[j + 1u] = (uint16_t)(tile_base + j);
        map[j + 1u + 0x20u] = (uint16_t)(tile_base + j + 0x10u);
    }
    map[0] = 0u;
    map[6] = 0u;
    map[0x20u] = 0u;
    map[0x26u] = 0u;
}

uint32_t DrawMonDescriptorStatus_C(uint32_t monIndex, uint32_t descriptorOffset,
                             uint32_t isDouble)
{
    uint32_t label_idx;
    uint32_t tile_base;
    uint32_t map_addr;
    uint16_t bg0cnt;
    const uint8_t *tokens;

    if (descriptorOffset == 0x8Cu)
    {
        label_idx = 0u;
        tile_base = BUG36_TILE_BASE;
    }
    else if (descriptorOffset == 0x9Au)
    {
        label_idx = 1u;
        tile_base = BUG36_TILE_BASE + BUG36_TILE_STRIDE;
    }
    else if (descriptorOffset == 0xA8u)
    {
        label_idx = 2u;
        tile_base = BUG36_TILE_BASE + 2u * BUG36_TILE_STRIDE;
    }
    else if (descriptorOffset == 0x00u)
    {
        label_idx = 3u;
        tile_base = BUG36_TILE_BASE;      /* 复用块 0：offset 0 与 0x8C/0x9A/0xA8 不同屏 */
    }
    else if (descriptorOffset == 0x70u)
    {
        label_idx = 4u;                   /* 可以参加：选宠专用空闲块，避开 0x1A0 昵称 tile */
        tile_base = BUG64_TILE_CAN_ENTER;
    }
    else if (descriptorOffset == 0x7Eu)
    {
        label_idx = 5u;                   /* 不能参加：选宠专用空闲块 */
        tile_base = BUG64_TILE_CANNOT_ENTER;
    }
    else
        return 0u;

    if (monIndex > 5u)
        return 0u;

    map_addr = BUG36_DESC_MAP_PTRS[monIndex + (isDouble != 0u ? 6u : 0u)];
    if (map_addr < 0x0600F000u || map_addr >= 0x0600F800u)
        return 0u;

    bg0cnt = BUG36_BG0CNT;
    if (((bg0cnt >> 2) & 3u) != 1u)
        return 0u;

    tokens = BUG36_LABEL_PTRS[label_idx];
    if ((uintptr_t)tokens < ADDR_ROM_BASE || (uintptr_t)tokens >= ADDR_GAME_BIN)
        return 0u;
    if (!dmd_tokens_ok(tokens))
        return 0u;

    dmd_draw_normal((volatile uint16_t *)(uintptr_t)map_addr,
                    tile_base,
                    tokens);
    return 1u;
}
