/* Safari (狩猎地带) 战斗四格选项菜单中文字形布局适配。
 *
 * 根因：原版 8px 日文字形下，四格菜单右侧选项从 tile 列 25 起排，tile 列 24
 * 留给被选中的箭头光标格；中文 12px 字形后，右侧选项会落到 tile 列 24，
 * 游戏每次清/画光标都会把该列整格覆盖成底色或箭头，导致「树」「逃」缺字。
 *
 * 修法（游戏侧排版，不改译文）：
 *  - Safari 菜单正文起点由 left=19 改为 left=18（0x0812699E）腾出右侧余量；
 *  - 仅在 Safari 战斗（gBattleTypeFlags & 0x80）时，把四格光标改画到不与
 *    10 列正文重叠的位置：左列箭头放左侧边框列 17；右列正文结束后的空列
 *    （上排列 28、下排列 26）画水平翻转的 ◀；
 *  - 非 Safari 战斗（普通战斗主菜单等）原样保留原函数行为。
 * ARCH: 根因=0x0812699E 菜单 left=19 与 0x0802B828/0x0802B7F0 光标固定占 tile 列 24，12px 中文右列首字被清格/箭头覆盖; 已修根因=仅 Safari 战斗改 left=18 并把光标移到正文外列（左边框列17、右列后空列28/26）
 */
#include "game.h"

static volatile uint16_t *vram_u16(uint32_t addr)
{
    return (volatile uint16_t *)(uintptr_t)addr;
}

static void safari_write_pair(uint32_t row, uint32_t col,
                              uint16_t upper, uint16_t lower)
{
    uint32_t addr = 0x0600C000u + (row * 32u + col) * 2u;

    vram_u16(addr)[0] = upper;
    vram_u16(addr + 0x40u)[0] = lower;   /* 下一 tilemap 行（+32 u16） */
}

static uint32_t cursor_slot_offset(uint32_t idx)
{
    return (idx & 1u) * 12u + ((idx & 2u) >> 1) * 128u;
}

/* 原版 0x0802B828：清掉指定四格光标格的背景/还原。 */
void SafariMenu_CursorClear_C(uint32_t idx)
{
    if ((*(volatile uint16_t *)(uintptr_t)ADDR_BATTLE_TYPE_FLAGS & 0x0080u) != 0u) {
        switch (idx & 3u) {
        case 0u:
            safari_write_pair(35u, 17u, 0x1015u, 0x1015u);
            break;
        case 1u:
            safari_write_pair(35u, 28u, 0x1016u, 0x1016u);
            break;
        case 2u:
            safari_write_pair(37u, 17u, 0x1015u, 0x1015u);
            break;
        default:
            safari_write_pair(37u, 26u, 0x1016u, 0x1016u);
            break;
        }
        return;
    }

    {
        uint32_t off = cursor_slot_offset(idx);
        vram_u16(0x0600C8E4u + off)[0] = 0x1016u;
        vram_u16(0x0600C924u + off)[0] = 0x1016u;
    }
}

/* 原版 0x0802B7F0：在指定四格光标格画箭头。 */
void SafariMenu_CursorDraw_C(uint32_t idx, uint32_t tile_base)
{
    uint16_t upper = (uint16_t)(tile_base + 1u);
    uint16_t lower = (uint16_t)(tile_base + 2u);

    if ((*(volatile uint16_t *)(uintptr_t)ADDR_BATTLE_TYPE_FLAGS & 0x0080u) != 0u) {
        switch (idx & 3u) {
        case 0u:
            safari_write_pair(35u, 17u, upper, lower);
            break;
        case 1u:
            safari_write_pair(35u, 28u,
                              (uint16_t)(0x0400u | upper),
                              (uint16_t)(0x0400u | lower));
            break;
        case 2u:
            safari_write_pair(37u, 17u, upper, lower);
            break;
        default:
            safari_write_pair(37u, 26u,
                              (uint16_t)(0x0400u | upper),
                              (uint16_t)(0x0400u | lower));
            break;
        }
        return;
    }

    {
        uint32_t off = cursor_slot_offset(idx);
        vram_u16(0x0600C8E4u + off)[0] = upper;
        vram_u16(0x0600C924u + off)[0] = lower;
    }
}
