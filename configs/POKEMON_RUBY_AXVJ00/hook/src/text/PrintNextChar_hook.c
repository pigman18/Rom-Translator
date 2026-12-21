/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档116: tm0/tm1/tm2 每字按实际 advance 累加行游标（F7 Normal 12/Small 10，PCS 8），FD 占位符递归继承并回写同一游标；已删除按源串反推相位的 `grid_width_adv`。
 * 文档41-修复心得: // tm3 落址必须用原版线性公式 TB+2+curX+curTX+30*(curY+curTY)，禁止按 band 折叠或按场景打补丁。
 * 文档41-修复心得: // 像素游标必须由实际绘制宽度累加（谁画谁记账），不要从源码串反推宽度（FD 01 内联占位符会少算）。
 */
/* =====================================================================================
 * PrintNextChar_hook.c — AXVJ 12px 文本渲染器（解码 + tm/fn 分发）
 *
 * 目标：只做「打印一个字符」这件事的解码与分发。控制码状态机、字形取址、
 * tile 落址、4bpp 合成、游标推进在 text_draw.c；清屏、场景判据、血条装饰、
 * 摘要标签池、训练家名映射全部不在本文件——它们属于游戏侧（见
 * docs/通用/13-AI编程架构门禁规范.md）。
 *
 * 协议（与流水线一致）：
 *   F7 00 hi lo   4B / 12px  → CHS Normal 字库，gidx = lead_adjust(hi)*256+lo
 *   PCS 单字节    1B / 8px   → 走原版 GetGlyphTilePointers（标点用日版原字形）
 *   FA..FF 控制码             → 原版状态机
 *
 * 分发（对齐 pokeruby sPrintGlyphFuncs[]，落址实现在 text_draw.c）：
 *   textMode 0 → 线性（TB + TILE_OFFSET，TO += 2*delta）
 *   textMode 1 → 屏幕格网格（中文 7168 字形无法预载，见 text_grid.h）
 *   textMode 2 → win[0x20] 缓冲指针，按像素步进推进
 *   textMode 3 → tile = TB + 2 + col + 30*row（线性）
 *   textMode 4/5/6 → 无模板使用，明确 no-op（见 text_draw.c §11）
 *
 *   fontNum 分派：grid_font_select(fontNum) 选 Small/Normal 字库，供流宽度累计；
 *   对应 pokeruby sWriteGlyphTilemapFuncs[fontNum] 的选择点。
 * ===================================================================================== */
#include "game.h"
#include "text_grid.h"
#include "text_control.h"
#include "text_draw.h"

/* =====================================================================
 * §6b 行像素游标（tm0/tm1/tm2；tm3 仍在 WIN_TILE_OFFSET）
 * “谁画谁记账”：每画一个字按实际 advance 累加 WIN_LINE_WPX，换行/新串归零。
 * FD 占位符递归展开时继承外层行宽，画完后的外层后续字符也从累计值继续；
 * 不再按当前源串前缀重算——否则 FD 展开子串相位归零、外层只把 FD xx 算 8px。
 * ===================================================================== */
static unsigned grid_line_wpx_get(TextPrinter *win)
{
    return (unsigned)win_u16(win, WIN_LINE_WPX);
}

/* =====================================================================
 * §12 textMode 分发表（pokeruby sPrintGlyphFuncs[textMode] 同构）
 * ===================================================================== */
typedef int (*GlyphFn)(TextPrinter *win, uint8_t c, uint16_t gidx,
                       unsigned wpx, int is_chs);

static const GlyphFn sPrintGlyphFuncs[7] = {
    PrintGlyph_TextMode0,
    PrintGlyph_TextMode1,
    PrintGlyph_TextMode2,
    PrintGlyph_TextMode3,
    PrintGlyph_TextMode4,
    PrintGlyph_TextMode5,
    PrintGlyph_TextMode6,
};

/* =====================================================================
 * §13 唯一导出
 * ===================================================================== */
int PrintNextChar_Hook(TextPrinter *win)
{
    uint16_t index;
    const uint8_t *text;
    const uint8_t *p;
    uint8_t c;
    uint16_t gidx;
    unsigned wpx;
    unsigned tm;
    int is_tm3;
    int fresh;

    if (!win)
        return 0;
    index = win_u16(win, WIN_TEXT_INDEX);
    text  = (const uint8_t *)(uintptr_t)win_u32(win, WIN_TEXT_PTR);
    if (!text)
        return 0;
    p = text + index;
    c = *p;
    is_tm3 = grid_is_tm3(win);
    fresh = (index == 0u && win_u8(win, WIN_CURSOR_TILE_X) == 0u);

    /* 新串首字（含占位符在行首展开）：行像素游标归零；
     * 行中占位符递归 index==0 但 curTX!=0，保持外层累计值。 */
    if (fresh) {
        if (is_tm3)
            grid_tm3_wpx_set(win, 0u);
        else
            win_set_u16(win, WIN_LINE_WPX, 0u);
    }

    win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(index + 1u));

    if (c >= PCS_CTRL_BASE)
        return grid_control(win, c, (uint16_t)(index + 1u));

    if (is_tm3)
        wpx = fresh ? 0u : grid_tm3_wpx(win);
    else
        wpx = grid_line_wpx_get(win);

    /* textMode 分派：sPrintGlyphFuncs[textMode]（越界归入无模板使用的 tm6） */
    tm = win_u8(win, WIN_TEXTMODE);
    if (tm >= 7u)
        tm = 6u;

    if (c == 0xF7u && p[1] == 0u) {
        GridFontSel sel;
        unsigned adv;

        gidx = (uint16_t)(GRID_LEAD_ADJUST(p[2]) * 256u + (unsigned)p[3]);
        (void)sPrintGlyphFuncs[tm](win, c, gidx, wpx, 1);
        grid_font_select(win_u8(win, WIN_FONTNUM_REAL), &sel);
        adv = sel.advance;
        win_set_u16(win, WIN_TEXT_INDEX, (uint16_t)(index + 4u));
        if (!is_tm3)
            win_set_u16(win, WIN_LINE_WPX, (uint16_t)(wpx + adv));
        return 1;
    }

    (void)sPrintGlyphFuncs[tm](win, c, 0u, wpx, 0);
    if (!is_tm3)
        win_set_u16(win, WIN_LINE_WPX,
                    (uint16_t)(wpx + grid_pcs_advance(win)));
    return 1;
}
