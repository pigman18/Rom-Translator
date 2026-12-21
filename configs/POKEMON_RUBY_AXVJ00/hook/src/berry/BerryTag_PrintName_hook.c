/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档89-树果搅拌机选果与全树果标签场景-20261216: // gBerries 内联 7B 短名未翻译，不能动 stride；按 gSpecialVar_ItemId 调 ItemId_GetName，沿用原 left/top 调 Menu_PrintText。
 */
/*
 * BerryTag_PrintName_hook.c — 树果标签页（きのみのタグ）短名汉化
 *
 * ═══ 根因 ═══
 * JP 树果标签打印函数 0x081411FC 在 0x08141228..0x0814122E 处调用
 *   Menu_PrintText(berryInfo->name, left=15, top=4)
 * 直接传 gBerries[] 结构内联的 7 字节日文短名（クラボ/カゴ/…），
 * 该表（0x083A1050，stride 28，name[7]@0）未翻译；43 个树果的短名
 * 与已汉化的道具名（樱子果/零余果/…）逐项完全相同。
 *
 * ═══ 修法（游戏侧、单点打印源替换）═══
 * patches/berry_tag_cn.asm 把 0x0814122E 的 bl Menu_PrintText 改跳
 * 0x081B50D0 跳板 → 本函数。保留原 r1=15 / r2=4 参数，按
 * gSpecialVar_ItemId（0x0203825C，u16）调 ItemId_GetName（JP 0x080A5378，
 * 流水线已将其重定向到道具名中文表）取译文，再调 Menu_PrintText 打印。
 * 不扩 gBerries stride、不动 BerryTag 其他字段/字符串。
 */
#include <stdint.h>
#include "game.h"

#define ADDR_SPECIAL_ITEM_ID 0x0203825Cu

typedef const uint8_t *(*item_get_name_fn)(uint16_t item_id);
typedef void (*menu_print_fn)(const uint8_t *text, uint32_t left, uint32_t top);

void BerryTag_PrintName_C(uint32_t berry_info_unused, uint32_t left, uint32_t top)
{
    uint16_t item_id = *(volatile uint16_t *)(uintptr_t)ADDR_SPECIAL_ITEM_ID;
    const uint8_t *name;

    (void)berry_info_unused;
    name = ((item_get_name_fn)(ADDR_ITEM_GET_NAME | 1u))(item_id);
    ((menu_print_fn)(ADDR_MENU_PRINT_TEXT | 1u))(name, left, top);
}
