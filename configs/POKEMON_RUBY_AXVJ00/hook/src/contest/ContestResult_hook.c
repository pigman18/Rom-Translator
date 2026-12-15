/* ContestResult_hook.c — 华丽大赛结果页（底部提示宽度 + 四行选手名）
 *
 * BUG-57：底部提示条走 JP 0x080BE364（sub_80C3158）→ RenderTextHandleBold
 *   把 F7 中文按 textMode=2 画进 0x02018068 缓冲（每 8px 列 64B），再由
 *   sub_80C3158 按「列」拷进 4 个 64x32 OBJ 精灵。
 *   JP 用 StringLength 字节数 = 列数（1 字 1 字节 1 列），中文 F7 是 4B/字，
 *   且 12px 字体每字 1~2 列。这里把 0x080BE40E 的 StringLength 换成
 *   ContestResult_GetCols（ceil(像素宽/8)）；把 0x080BE678 的居中函数换成
 *   ContestResult_GetBannerX（112 - 像素宽/2，与原版 112-4*字节数 同构）。
 *   另：text_draw.c 的 grid_emit_tm2 对 Normal 字体改为整列写入，避免
 *   y=2..5 被截、y=0..5 残留旧缓冲。
 *
 * BUG-58/59：结果页四行名字由 JP 0x080BD49C（sub_80C226C）分两次打印：
 *   ① left=7, tileOffset=0x302+a0*20: [玩家红] + 昵称
 *   ② left=12, tileOffset=0x352+a0*16: [玩家红] + "/" + 训练家名
 *   对手昵称表被流水线 struct_name_ptr_fold 折叠：gContestMons[i].nickname
 *   槽是 FF 00 + u32 指针（struct+4 = nickname+2）。这里直接解引用指针
 *   取译文；玩家昵称走 MonName_ForDisplay（未改名→中文种名）。对手训练家
 *   名原表 +13 仍是日文，按 CN 参考 ROM 0x083C9424 的 60 条对照表查中文；
 *   玩家训练家名走 TrainerName_ForDisplayText（ユウキ→祐树）。
 *   只读，不改存档/表。
 */
#include <stdint.h>
#include "ContestNames_data.h"

#define CONTEST_MONS      0x0203826Cu
#define CONTEST_PLAYER_IDX 0x02038391u
#define GDSB              0x0202362Cu
#define GMENU_WIN         0x0202E658u
#define TEXT_INIT_PRINT   0x080030A9u

typedef void (*TextInitPrintFn)(void *win, const uint8_t *text,
                                uint16_t tileStartOffset,
                                uint8_t left, uint8_t top);
typedef uint16_t (*PrintFn)(const uint8_t *string);

extern uint32_t GetStringWidth(const uint8_t *buf, uint32_t max_bytes);
extern const uint8_t *MonName_ForDisplay(uint16_t species, const uint8_t *nickname);
extern const uint8_t *TrainerName_ForDisplayText(const uint8_t *p);

/* 0x080BE40E 原 bl StringLength：返回底部提示条占用的 8px OBJ 列数。 */
unsigned ContestResult_GetCols(const uint8_t *string)
{
    uint32_t w;

    if (!string)
        return 0u;
    w = GetStringWidth(string, 0xFFFFu);
    return (w + 7u) >> 3;
}

/* 0x080BE678 原 sub_80C34AC：112 - 4*StringLength（半像素宽）。
 * 调用方随后 +4 得到精灵 x；对中文改为 112 - 像素宽/2。 */
uint16_t ContestResult_GetBannerX(const uint8_t *string)
{
    uint32_t w;

    if (!string)
        return 112u;
    w = GetStringWidth(string, 0xFFFFu);
    return (uint16_t)(112u - (w >> 1));
}

static uint8_t *CopyUntilFF(uint8_t *dst, const uint8_t *src)
{
    unsigned i = 0u;

    if (!src)
        return dst;
    while (i < 64u) {
        uint8_t c = src[i];
        if (c == 0xFFu)
            break;
        dst[i] = c;
        ++i;
    }
    dst[i] = 0xFFu;
    return dst + i;
}

static int EqFF8(const uint8_t *a, const uint8_t *b)
{
    unsigned i;

    for (i = 0u; i < 8u; ++i) {
        if (a[i] != b[i])
            return 0;
        if (b[i] == 0xFFu)
            return 1;
    }
    return 0;
}

static const uint8_t *ResolveNickname(uint8_t idx)
{
    const uint8_t *mon = (const uint8_t *)(uintptr_t)(
        CONTEST_MONS + (uint32_t)idx * 64u);
    const uint8_t *nick = mon + 2u;
    uint16_t species = (uint16_t)(mon[0] | ((uint16_t)mon[1] << 8));
    const uint8_t *disp;

    /* 流水线 struct_name_ptr_fold：nickname[0]=FF, [1]=00, +2 处 u32 指针 */
    if (nick[0] == 0xFFu && nick[1] == 0x00u) {
        uint32_t ptr = (uint32_t)nick[2]
                     | ((uint32_t)nick[3] << 8)
                     | ((uint32_t)nick[4] << 16)
                     | ((uint32_t)nick[5] << 24);
        if (ptr >= 0x08000000u && ptr < 0x0A000000u)
            return (const uint8_t *)(uintptr_t)ptr;
    }
    disp = MonName_ForDisplay(species, nick);
    if (disp)
        return disp;
    return nick;
}

static const uint8_t *ResolveTrainer(uint8_t idx)
{
    const uint8_t *mon = (const uint8_t *)(uintptr_t)(
        CONTEST_MONS + (uint32_t)idx * 64u);
    const uint8_t *tr = mon + 13u;
    const uint8_t *disp;
    unsigned i;

    if (idx != *(const volatile uint8_t *)(uintptr_t)CONTEST_PLAYER_IDX) {
        for (i = 0u; i < 60u; ++i) {
            if (EqFF8(tr, kContestTrainerJp[i]))
                return kContestTrainerCn[i];
        }
    }
    disp = TrainerName_ForDisplayText(tr);
    if (disp)
        return disp;
    return tr;
}

void ContestResult_PrintRow(uint8_t idx)
{
    uint8_t *p;
    uint8_t top = (uint8_t)(idx * 3u + 4u);
    int isPlayer = (idx == *(const volatile uint8_t *)(uintptr_t)CONTEST_PLAYER_IDX);
    const uint8_t *nick = ResolveNickname(idx);
    uint8_t trainer_left = 15u;                    /* 固定列：x120，5字名 x56..115 不裁切 */

    /* 第一段：玩家红 + 昵称 */
    p = (uint8_t *)(uintptr_t)GDSB;
    if (isPlayer) {
        *p++ = 0xFCu;
        *p++ = 0x01u;
        *p++ = 0x02u;
    }
    CopyUntilFF(p, nick);
    ((TextInitPrintFn)(uintptr_t)TEXT_INIT_PRINT)(
        (void *)(uintptr_t)GMENU_WIN,
        (const uint8_t *)(uintptr_t)GDSB,
        (uint16_t)(0x302u + (uint32_t)idx * 20u),
        7u, top);

    /* 第二段：玩家红 + 训练家名（去掉斜杠）
     * 固定起点 left=15（x120）：全部行对齐同一列；以 5 字最长宝可梦名
     * （多刺菊石兽）实测定标：left=14 会裁掉末字右缘，left=15 可完整放下。 */
    p = (uint8_t *)(uintptr_t)GDSB;
    if (isPlayer) {
        *p++ = 0xFCu;
        *p++ = 0x01u;
        *p++ = 0x02u;
    }
    CopyUntilFF(p, ResolveTrainer(idx));
    ((TextInitPrintFn)(uintptr_t)TEXT_INIT_PRINT)(
        (void *)(uintptr_t)GMENU_WIN,
        (const uint8_t *)(uintptr_t)GDSB,
        (uint16_t)(0x352u + (uint32_t)idx * 16u),
        trainer_left, top);
}
