/* PokeNav_LeftLocName_hook — 领航员左栏地点名（0x080EC2E0）中文对齐。
 *
 * 原函数流程（反汇编 0x080EC2E0）：
 *   r5 = *gPokenavStructPtr (blk)
 *   mapsec = ldrh [blk + 0xCEEA + sel*8]
 *   GetMapNameString(blk+0x878C, mapsec, 0)
 *   r4 = 字符串字节长度；若 r4 <= 9，在 blk+0xD138 前置 (10 - r4) 个 0x00
 *   ，再 StringCopy(0xD138+lead, 0x878C) → InitWindow(0x25) →
 *   Menu_PrintText(blk+0xD138, 0, 5)。
 *
 * 日文 1B=8px，补前导空格 = 右对齐到 10 列（80px）并清掉旧列。
 * 译文 F7 中文 1 字 4B：3 字即 12B > 9 → r4 判断跳过补空格，变成
 * 左对齐、且 12px 字比日文 10 列窄，旧地点名留在 tilemap 右端（列表
 * 拖到末尾时左栏「彩幽市」后面残留旧地名的列）。
 *
 * 修法（游戏侧原函数参数/宽度计算）：用 GetStringWidth 取真实像素宽，
 * 在 80px 字段内按 8px 空格计算前导空格数 = (80 - width) >> 3，与日文
 * 8px 情形逐字节等价；中文 3 字 36px → 5 空格(40px) 起步、结束 76px，
 * 4 字 48px → 4 空格起步、结束 80px，覆盖整 10 列且右对齐。
 */
#include "game.h"

typedef void *(*get_map_name_t)(uint8_t *dest, uint32_t mapsec, uint32_t flag);
typedef void (*init_win_t)(uint32_t id);
typedef void (*menu_print_t)(const uint8_t *str, uint32_t left, uint32_t top);
typedef void (*str_copy_t)(uint8_t *dst, const uint8_t *src);

#define ADDR_GET_MAP_NAME 0x080F6F1Cu
#define ADDR_INIT_WIN     0x0806F158u
#define ADDR_MENU_PRINT   0x0806F16Cu
#define ADDR_STR_COPY     0x080042E8u

#define OFF_SRC           0x878Cu
#define OFF_DEST          0xD138u
#define OFF_LOCATIONS     0xCEEAu
#define FIELD_PX          80u

/* ARCH: 根因=0x080EC2E0 按字节长度补前导空格，F7中文字节数>9不补导致左对齐且旧地点列残留; 已修根因=按 GetStringWidth 像素宽度补前导空格对齐80px字段并覆盖旧列 */
void PokeNav_LeftLocName_hook_C(uint32_t sel)
{
    uint8_t *blk = *(uint8_t **)(uintptr_t)ADDR_POKENAV_BLK_PTR;
    uint8_t *src;
    uint8_t *dst;
    uint32_t mapsec;
    uint32_t width;
    uint32_t lead;
    uint32_t i;
    get_map_name_t get_name = (get_map_name_t)(ADDR_GET_MAP_NAME | 1u);
    init_win_t init = (init_win_t)(ADDR_INIT_WIN | 1u);
    menu_print_t print = (menu_print_t)(ADDR_MENU_PRINT | 1u);
    str_copy_t copy = (str_copy_t)(ADDR_STR_COPY | 1u);

    if (!blk)
        return;
    src = blk + OFF_SRC;
    dst = blk + OFF_DEST;
    mapsec = *(uint16_t *)(void *)(blk + OFF_LOCATIONS
                                   + (sel & 0xFFu) * 8u);
    get_name(src, mapsec, 0u);
    width = GetStringWidth(src, 64u);
    lead = 0u;
    if (width < FIELD_PX)
        lead = (FIELD_PX - width) >> 3;
    if (lead > 10u)
        lead = 10u;
    for (i = 0u; i < lead; ++i)
        dst[i] = 0x00u;
    copy(dst + lead, src);
    init(0x25u);
    print(dst, 0u, 5u);
}
