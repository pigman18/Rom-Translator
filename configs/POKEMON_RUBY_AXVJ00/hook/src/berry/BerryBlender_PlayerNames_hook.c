/*
 * BerryBlender_PlayerNames_hook.c — 树果搅拌机对手（伙伴）名称汉化
 *
 * ═══ 根因（实测 JP 反汇编）═══
 * JP 函数 0x0804BA90（Blender_SetPlayerNamesLocal）把三个对手名当作
 * 连续日文字符串处理：只加载一个基址字面量 0x081EC1D6（おじさん），
 * 再用 adds r4,#6 / adds r4,#0xc 取 おとこのこ / おんなのこ。
 *   0x081EC1D6 おじさん   （5B+FF，步进 6）
 *   0x081EC1DC おとこのこ （6B+FF，步进 6）
 *   0x081EC1E2 おんなのこ （6B+FF）
 * 翻译流水线只发现基址字面量 0x0804BAEC/0x0804BB34/0x0804BB88，按条目
 * 「おじさん→叔叔」把基址重定位到新区 F7 串（8B+FF）；后两处仍按
 * base+6 / base+12 读，落在「叔叔」字节/填充中，画面出现乱码/空白
 * （排行榜/QTE/结果页的 1、2 名）。おとこのこ/おんなのこ 两个条目没有
 * 指针源，流水线未注入。
 *
 * ═══ 修法（游戏侧，整函数入口替换）═══
 * patches/berry_blender_cn.asm 把 0x0804BA90 入口 8B 改为
 *   ldr r3, =(BerryBlender_PlayerNames_C | 1); bx r3; .pool
 * 本函数按原函数分支逐项复刻：写 gInGameOpponentsNo（0x03004764）、
 * gBerryBlenderData->playersNo（[0x03004784]+0x7E，2/3/4），并把玩家名
 * （0x02024C04）与三个对手名分别 StringCopy 到 [0x030028E8] 四个槽位
 * （步进 0x1C，原函数原样）。三个对手名改为独立的 F7 中文串，编码严格
 * 对应 configs/POKEMON_RUBY_AXVJ00/translate/texts_translated.json：
 *   おじさん   → 叔叔（f7 00 0c 2a ×2）
 *   おとこのこ → 男孩（f7 00 09 c6 f7 00 04 c8）
 *   おんなのこ → 女孩（f7 00 0a 0b f7 00 04 c8）
 * 不改 0x081EC1D6 原串结构，也不动 gLinkPlayers 宽度。
 */
#include <stdint.h>

#define ADDR_PLAYER_NAME        0x02024C04u /* gSaveBlock2 玩家名（JP 实测） */
#define ADDR_LINK_PLAYERS_NAMES 0x030028E8u /* gLinkPlayers[0].name，槽距 0x1C */
#define ADDR_INGAME_OPPONENTS   0x03004764u /* gInGameOpponentsNo */
#define ADDR_BLENDER_DATA_PTR   0x03004784u /* gBerryBlenderData 指针 */
#define LINK_PLAYER_NAME_STRIDE 0x1Cu
#define BLENDER_PLAYERS_NO_OFFS 0x7Eu

static const uint8_t sNameOjisan[] = {
    0xF7, 0x00, 0x0C, 0x2A, 0xF7, 0x00, 0x0C, 0x2A, 0xFF /* 叔叔 */
};

static const uint8_t sNameOtokonoko[] = {
    0xF7, 0x00, 0x09, 0xC6, 0xF7, 0x00, 0x04, 0xC8, 0xFF /* 男孩 */
};

static const uint8_t sNameOnnanoko[] = {
    0xF7, 0x00, 0x0A, 0x0B, 0xF7, 0x00, 0x04, 0xC8, 0xFF /* 女孩 */
};

static void string_copy_eos(uint8_t *dst, const uint8_t *src)
{
    for (;;)
    {
        uint8_t c = *src++;
        *dst++ = c;
        if (c == 0xFFu)
            return;
    }
}

static void set_players_no(uint8_t count)
{
    volatile uint8_t *pp = *(volatile uint8_t * volatile *)(uintptr_t)ADDR_BLENDER_DATA_PTR;
    uint8_t *blender;

    if (pp == (volatile uint8_t *)0)
        return;
    blender = (uint8_t *)(uintptr_t)pp;
    blender[BLENDER_PLAYERS_NO_OFFS] = count;
}

void BerryBlender_PlayerNames_C(uint32_t no_of_opponents_raw)
{
    uint8_t no_of_opponents = (uint8_t)no_of_opponents_raw;
    uint8_t *dst = (uint8_t *)(uintptr_t)ADDR_LINK_PLAYERS_NAMES;
    const uint8_t *player = (const uint8_t *)(uintptr_t)ADDR_PLAYER_NAME;
    volatile uint8_t *ingame = (volatile uint8_t *)(uintptr_t)ADDR_INGAME_OPPONENTS;

    switch (no_of_opponents)
    {
    case 0:
        *ingame = 0;
        break;
    case 1:
        *ingame = 1;
        set_players_no(2);
        string_copy_eos(dst, player);
        string_copy_eos(dst + LINK_PLAYER_NAME_STRIDE, sNameOjisan);
        break;
    case 2:
        *ingame = 2;
        set_players_no(3);
        string_copy_eos(dst, player);
        string_copy_eos(dst + LINK_PLAYER_NAME_STRIDE, sNameOjisan);
        string_copy_eos(dst + LINK_PLAYER_NAME_STRIDE * 2, sNameOtokonoko);
        break;
    case 3:
        *ingame = 3;
        set_players_no(4);
        string_copy_eos(dst, player);
        string_copy_eos(dst + LINK_PLAYER_NAME_STRIDE, sNameOjisan);
        string_copy_eos(dst + LINK_PLAYER_NAME_STRIDE * 2, sNameOtokonoko);
        string_copy_eos(dst + LINK_PLAYER_NAME_STRIDE * 3, sNameOnnanoko);
        break;
    default:
        break;
    }
}
