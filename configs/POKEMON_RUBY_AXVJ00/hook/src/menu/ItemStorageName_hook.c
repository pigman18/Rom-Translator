/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档116: 在栈上构造 `FC 14 06 + 原名称串 + FC 14 00 + FF` 后原样调用 `Menu_PrintText`（保留 r1/r2），把 PCS 步进压到 6px 以容纳 72px 名称列。
 */
/* =====================================================================================
 * ItemStorageName_hook.c — 电脑道具列表名称打印（PC item storage）
 *
 * PC 道具列表名称列仅 72px；中文道具名（如「PP多项全补剂」72px=2 半角+5 汉字）
 * 在默认 8px PCS 步进下为 76px，会压到右侧数量列（x200 起）。
 * 列表三处绘制均走 Menu_PrintText：用 FC 14 06 临时把半角步进设为 6px
 * （中文 F7 仍 12px），并追加 FC 14 00 复位；不改变任何编号/文本数据。
 * ===================================================================================== */
#include <stdint.h>
#include "game.h"

#define ITEM_NAME_BUF_MAX 64u

typedef void (*menu_print_fn)(const uint8_t *text, uint32_t left, uint32_t top);

void ItemStorage_PrintItemName_C(const uint8_t *src, uint32_t left, uint32_t top)
{
    uint8_t buf[ITEM_NAME_BUF_MAX];
    unsigned i = 0u;
    unsigned j = 0u;

    if (!src)
        return;

    buf[i++] = 0xFCu;
    buf[i++] = 0x14u;
    buf[i++] = 0x06u;
    while (i + 4u < ITEM_NAME_BUF_MAX) {
        uint8_t c = src[j++];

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
