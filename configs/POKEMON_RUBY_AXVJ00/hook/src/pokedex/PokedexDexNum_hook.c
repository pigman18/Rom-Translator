/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档127: 栈构造 `FC 14 06 + 原 3 位数字 + FC 14 00 + FF` 后原样调 `Menu_PrintText`，编号 6px 步进。
 */
/* =====================================================================================
 * PokedexDexNum_hook.c — 图鉴列表编号打印（PCS 步进 8px → 6px）
 *
 * CreateMonDexNum 在 0x0808ACCA 调 Menu_PrintText(text, x+1, y) 打印 3 位编号；
 * 引擎 tm1 默认 PCS 8px 步进，编号占满 3 个 8px tile 列。这里用原版 FC 14 控制码
 * 临时把半角步进设为 6px（中文 F7 不受影响），并在串尾复位为 0；
 * 与 PC 道具列表 ItemStorage_PrintItemName_C 同一语义，不改编号数据与坐标。
 * ===================================================================================== */
#include <stdint.h>
#include "game.h"

#define DEXNUM_SPACING 6u
#define DEXNUM_BUF_MAX 16u

typedef void (*menu_print_fn)(const uint8_t *text, uint32_t left, uint32_t top);

void PokedexDexNum_Print_C(const uint8_t *digits, uint32_t left, uint32_t top)
{
    uint8_t buf[DEXNUM_BUF_MAX];
    unsigned i = 0u;
    unsigned j = 0u;

    if (!digits)
        return;

    buf[i++] = 0xFCu;
    buf[i++] = 0x14u;
    buf[i++] = DEXNUM_SPACING;
    while (i + 4u < DEXNUM_BUF_MAX) {
        uint8_t c = digits[j++];

        if (c == 0xFFu)
            break;
        buf[i++] = c;
    }
    buf[i++] = 0xFCu;
    buf[i++] = 0x14u;
    buf[i++] = 0x00u;
    buf[i++] = 0xFFu;

    ((menu_print_fn)(ADDR_MENU_PRINT_TEXT | 1u))(buf, left, top);
}
