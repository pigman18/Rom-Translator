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
 *   名原表 +13 仍是日文，按 CN 参考 ROM 0x083C9408 的 60 条对照表查中文；
 *   玩家训练家名走 TrainerName_ForDisplayText（ユウキ→祐树）。
 *   只读，不改存档/表。
 */
#include <stdint.h>
#include "game.h"
#include "ContestNames_data.h"

#define CONTEST_MONS      0x0203826Cu
#define CONTEST_PLAYER_IDX 0x02038391u
#define GDSB              0x0202362Cu
#define GMENU_WIN         0x0202E658u
#define TEXT_INIT_PRINT   (ADDR_TEXT_INIT_PRINT | 1u)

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
        if (ptr >= ADDR_ROM_BASE && ptr < ADDR_ROM_END)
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

/* ── 比赛流程里的名字复制总入口（2026-12-15）──────────────────────────
 * 流水线 struct_name_ptr_fold 把 gContestOpponents 的 nickname 槽折成
 * `FF 00 + u32 指针`；gContestMons[i] 运行期也是这个格式，而 trainerName
 * 槽保持日文原文。比赛流程里多处直接 `StringCopy(gStringVarX, ...)`：
 * 对折过的 nickname 只会拷出空串，对 trainerName 会拷出日文。
 * 这里把展示路径的 StringCopy 调用点统一换成本函数：
 *   - trainerName（offset 0x0D）：ResolveTrainer → 中文名；
 *   - nickname（offset 0x02）：仅当 `FF 00` 折叠形态时 ResolveNickname；
 *     玩家未折叠的日文种名保持原样，交给 PlaceholderString_Hook 按 species
 *     映射（支持 5 字名，避免写爆 20B gStringVar 缓冲）。
 * 返回值与 StringCopy 一致：指向写入的 0xFF 终止符。 */
static uint8_t *CopyRawName(uint8_t *dst, const uint8_t *src)
{
    unsigned i = 0u;

    if (!src)
        return dst;
    while (i < 64u) {
        uint8_t c = src[i];
        dst[i] = c;
        ++i;
        if (c == 0xFFu)
            break;
    }
    return dst + (i ? i - 1u : 0u);
}

uint8_t *ContestNameCopy(uint8_t *dst, const uint8_t *src)
{
    uintptr_t base = (uintptr_t)CONTEST_MONS;
    uintptr_t a = (uintptr_t)src;

    if (dst && src && a >= base && a < base + 4u * 64u) {
        uint32_t rel = (uint32_t)(a - base);
        uint8_t idx = (uint8_t)(rel / 64u);
        uint32_t off = rel % 64u;

        if (off == 13u)
            return CopyRawName(dst, ResolveTrainer(idx));
        if (off == 2u && src[0] == 0xFFu && src[1] == 0x00u)
            return CopyRawName(dst, ResolveNickname(idx));
    }
    return CopyRawName(dst, src);
}

/* 供给 PlaceholderString_Hook 兜底：若某个未替换的直拷把日文训练家名写进
 * gStringVar，占位符展开时仍能按 CN 参考名表换成中文。 */
const uint8_t *ContestTrainerName_Lookup(const uint8_t *p)
{
    unsigned i;

    if (!p || p[0] == 0xFFu || p[0] >= 0xF0u)
        return 0;
    for (i = 0u; i < 60u; ++i) {
        if (EqFF8(p, kContestTrainerJp[i]))
            return kContestTrainerCn[i];
    }
    return 0;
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

/* ── 比赛舞台右侧四张选手卡片名字（JP 反汇编实测）────────────────────
 * PrintContestantTrainerNameWithColor @0x080A9F98：
 *   颜色前缀 + '/' + gContestMons[i].trainerName
 *   Text_InitWindowAndPrintText(win=0x03004170, gDSB,
 *     592 + 22*turnOrder, tableT[2*order]-1, tableT[2*order+1])
 * PrintContestantMonNameWithColor @0x080AA028：
 *   颜色前缀 + gContestMons[i].nickname（原版再补 0x00 到 5 字节）
 *   tileOffset=512 + 20*turnOrder, left=tableM[2*order], top=tableM[2*order+1]
 * 名字源走与结果页相同的 Resolve*（fold 指针 / MonName / CN 训练家名表）。 */
#define CONTEST_CARD_WIN   0x03004170u
#define CONTEST_TURN_ORDER 0x02038392u
#define CONTEST_MON_TBL    ADDR_CONTEST_MON_TABLE
#define CONTEST_TRN_TBL    ADDR_CONTEST_TRAINER_TABLE
#define CONTEST_COPY_COLOR (ADDR_CONTEST_COPY_COLOR | 1u)   /* Contest_CopyStringWithColor(src,color) */

typedef uint8_t *(*CopyColorFn)(const uint8_t *src, uint8_t color);

static void ContestCard_BuildColor(const uint8_t *src, uint8_t color)
{
    uint8_t buf[64];
    unsigned i = 0u;

    if (src) {
        while (i < 62u) {
            uint8_t c = src[i];
            if (c == 0xFFu)
                break;
            buf[i] = c;
            ++i;
        }
    }
    buf[i] = 0xFFu;
    ((CopyColorFn)(uintptr_t)CONTEST_COPY_COLOR)(buf, color);
}

void ContestCard_TrainerWithColor(uint32_t contestant, uint32_t color)
{
    const uint8_t *src = ResolveTrainer((uint8_t)contestant);
    uint8_t order = *(const volatile uint8_t *)(uintptr_t)(
        CONTEST_TURN_ORDER + contestant);
    uint8_t left = *(const volatile uint8_t *)(uintptr_t)(
        CONTEST_TRN_TBL + (uint32_t)order * 2u);
    uint8_t top = *(const volatile uint8_t *)(uintptr_t)(
        CONTEST_TRN_TBL + (uint32_t)order * 2u + 1u);
    uint8_t buf[64];
    unsigned i = 0u, j = 0u;

    buf[i++] = 0xBAu;               /* "/" */
    if (src) {
        while (i < 62u) {
            uint8_t c = src[j++];
            if (c == 0xFFu)
                break;
            buf[i++] = c;
        }
    }
    buf[i] = 0xFFu;
    ((CopyColorFn)(uintptr_t)CONTEST_COPY_COLOR)(buf, (uint8_t)color);
    if (left)
        --left;
    ((TextInitPrintFn)(uintptr_t)TEXT_INIT_PRINT)(
        (void *)(uintptr_t)CONTEST_CARD_WIN,
        (const uint8_t *)(uintptr_t)GDSB,
        (uint16_t)(592u + (uint32_t)order * 22u),
        left, top);
}

void ContestCard_MonWithColor(uint32_t contestant, uint32_t color)
{
    const uint8_t *src = ResolveNickname((uint8_t)contestant);
    uint8_t order = *(const volatile uint8_t *)(uintptr_t)(
        CONTEST_TURN_ORDER + contestant);
    uint8_t left = *(const volatile uint8_t *)(uintptr_t)(
        CONTEST_MON_TBL + (uint32_t)order * 2u);
    uint8_t top = *(const volatile uint8_t *)(uintptr_t)(
        CONTEST_MON_TBL + (uint32_t)order * 2u + 1u);

    ContestCard_BuildColor(src, (uint8_t)color);
    ((TextInitPrintFn)(uintptr_t)TEXT_INIT_PRINT)(
        (void *)(uintptr_t)CONTEST_CARD_WIN,
        (const uint8_t *)(uintptr_t)GDSB,
        (uint16_t)(512u + (uint32_t)order * 20u),
        left, top);
}
