/*
 * BerryBlender_ResultName_hook.c — 树果搅拌机结果页树果名汉化
 *
 * ═══ 现象与根因（实测 JP 反汇编 + 结果帧 RAM）═══
 * 结果页每行「名次．伙伴名  树果名」的树果名来自
 *   Blender_PrintBlendingResults（0x0804EECC..0x0804F262）
 * case3 循环：
 *   0x0804F00C  r0 = gBerryBlenderData + 0xA1（内联 stringVar）
 *   0x0804F010  r6 = place
 *   0x0804F018  r1 = gBerryBlenderData + 0x126 + place*16
 *               = blendedBerries[place].name（结构体 16B，itemID@+0）
 *   0x0804F01C  bl StringCopy(stringVar, blendedBerries[place].name)
 *   0x0804F020..0x0804F02C  StringAppend(stringVar, gOtherText_Berry)
 *               （gOtherText_Berry 日文「のみ」被全局共享译成「仅」）
 * BlenderBerry.name 是 7B 内联日文短名（チーゴ/モモン/…），gBerries 表
 * 未翻译；道具名表（ItemId_GetName，汉化后返回樱子果/桃桃果/…）才是
 * 完整中文名。JP 长度按 8px 假名设计，一个 name[7] 放不下 3 个 12px
 * 汉字（F7 4B/字），且后面又拼接了「のみ」的后缀。
 *
 * ═══ 修法（游戏侧，单点替换结果页取树果名字节）═══
 * patches/berry_blender_cn.asm 把 0x0804F01C 起的 16B 改成内联调用桩：
 *   bl 0x0804F024；F020 跳过原 StringAppend 到 F02C；
 *   F024 ldr r3,[pc,#0] → F028 的 BerryBlender_ResultName_C|1；bx r3。
 * 本函数在 F01C 原参数 r0=stringVar、r1=blendedBerries[place].name 下：
 *   1) 由 src-2 读回 BlenderBerry.itemID（133..175 的树果道具）；
 *   2) 调已接入中文道具名表的 ItemId_GetName(itemID)（JP 0x080A5378）；
 *   3) 把完整中文名（F7 编码）含 EOS 拷入 stringVar。
 * 中文名已以「果」结尾，不需要日文后缀「のみ」，故 F020 直接跳到 F02C
 * 原菜单打印代码。玩家/伙伴名、名次、最高速度、时间的流程不变。
 * 注意：本函数地址在 game.bin（0x0880xxxx），距离 0x0804F01C 超过
 * Thumb BL ±4MB，故用函数内 8B 局部桩间接跳转。
 */
#include <stdint.h>

#define ADDR_ITEM_GET_NAME 0x080A5378u
#define BERRY_ITEM_ID_MIN  133u
#define BERRY_ITEM_ID_MAX  175u

typedef const uint8_t *(*ItemGetNameFn)(uint16_t item_id);

static void copy_string_eos(uint8_t *dst, const uint8_t *src)
{
    for (;;)
    {
        uint8_t c = *src++;
        *dst++ = c;
        if (c == 0xFFu)
            return;
    }
}

void BerryBlender_ResultName_C(uint8_t *dst, const uint8_t *jp_name)
{
    uint16_t item_id = *(const volatile uint16_t *)(jp_name - 2);
    const uint8_t *name = jp_name;

    if (item_id >= BERRY_ITEM_ID_MIN && item_id <= BERRY_ITEM_ID_MAX)
    {
        const uint8_t *cn = ((ItemGetNameFn)(ADDR_ITEM_GET_NAME | 1u))(item_id);
        if (cn != (const uint8_t *)0)
            name = cn;
    }
    copy_string_eos(dst, name);
}
