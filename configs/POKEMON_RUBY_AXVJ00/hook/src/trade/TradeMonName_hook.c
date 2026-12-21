/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档86-联机交换首屏汉化心得-20261215: // 0x080925BC 是单字节 OAM 渲染（不走 PrintNextChar），F7 中文必须接回文本引擎；该渲染器还被 PC 盒子名共用，需 dest 范围门禁。
 * 文档86-联机交换首屏汉化心得-20261215: // 选宠名槽宽 48px（左/右块各 48），超宽用游戏侧 left 调整，不换 Small 字号；VRAM 只接受 16/32 位写。
 */
/* TradeMonName_hook.c — Trade Center 队伍列表宝可梦名改查中文表（2026-12-14）
 *
 * 界面：宝可梦中心 2F → Trade Center → 双方就座后的队伍总览（选宝可梦）。
 *
 * 真正画 12 只名字的循环（日版，已反汇编核对）：
 *   0x080478B4  add r0, sp, #24        ; 名字缓冲
 *   0x080478B6  add r1, sp, #4         ; 昵称临时缓冲
 *   0x080478B8  bl  StringCopy         ; 昵称复制到 sp+24
 *   ...
 *   0x080478C8  ldr r3, =gUnknown_03004824
 *   0x080478CC  ldr r0, [r3]
 *   0x080478D0  ...                     ; 算坐标
 *   0x080478E0  bl  StringAppend        ; 追加性别符号到 r5
 *   0x08047916  bl  Text_InitWindow...  ; 打印 r5
 *
 * 注意：0x08047560 属于 sub_8049DE0 的状态机分支（选中信息），
 * 不是列表绘制，挂在那边看不到任何变化。
 *
 * hook 点 0x080478C8：名字已复制、性别尚未追加。把中文 F7 串写进
 * sp+4 起的同一局部区（昵称缓冲已用完），再把 r5 指向它；结构既有的
 * 性别追加与打印流程继续使用同一指针。只读，不改存档、共享字库或表。
 */
#include <stdint.h>
#include "game.h"

#define JP_NAME_TABLE  ((const uint8_t *)(uintptr_t)ADDR_SPECIES_NAMES_JP)
#define CN_NAME_TABLE  ((const uint8_t *)(uintptr_t)ADDR_SPECIES_NAMES_CHS)
#define EGG_NAME       ((const uint8_t *)(uintptr_t)ADDR_EGG_NAME)
#define NAME_COUNT     412u
#define JP_NAME_STRIDE 6u
#define CN_NAME_STRIDE 24u
#define NAME_BUF_CAP   24u

extern const uint8_t *MonName_ReverseLookupJpPrefix(
    const uint8_t *p, const uint8_t *jp_table, const uint8_t *cn_table,
    unsigned count, unsigned jp_stride, unsigned cn_stride,
    const uint8_t *egg_name);

/* 把中文 F7 串抄进 caller 缓冲；返回写入字节数（含 FF）。
 * 容量不足时强制在 cap-1 处终止，绝不越界。 */
unsigned TradeMonName_CopyCn(uint8_t *buf, unsigned cap, const uint8_t *src)
{
    unsigned i = 0u;

    if (!buf || !src || cap == 0u)
        return 0u;
    while (i < cap) {
        buf[i] = src[i];
        if (src[i] == 0xFFu)
            return i + 1u;
        ++i;
    }
    buf[cap - 1u] = 0xFFu;
    return cap;
}

/* 纯函数核心：命中就在 dst 写中文并返回 1，否则不动 dst 返回 0。
 * 表基址由调用方传入，便于宿主单元测试。 */
unsigned TradeMonName_ReplaceIntoCore(const uint8_t *src, uint8_t *dst,
                                      unsigned cap,
                                      const uint8_t *jp_table,
                                      const uint8_t *cn_table,
                                      unsigned count, unsigned jp_stride,
                                      unsigned cn_stride,
                                      const uint8_t *egg_name)
{
    const uint8_t *hit;

    if (!src || !dst || cap == 0u)
        return 0u;
    hit = MonName_ReverseLookupJpPrefix(src, jp_table, cn_table, count,
                                        jp_stride, cn_stride, egg_name);
    if (!hit)
        return 0u;
    TradeMonName_CopyCn(dst, cap, hit);
    return 1u;
}

/* 跳板调用的入口：拿 ROM 里的日/中名表。 */
unsigned TradeMonName_ReplaceInto(const uint8_t *src, uint8_t *dst,
                                  unsigned cap)
{
    return TradeMonName_ReplaceIntoCore(src, dst, cap, JP_NAME_TABLE,
                                        CN_NAME_TABLE, NAME_COUNT,
                                        JP_NAME_STRIDE, CN_NAME_STRIDE,
                                        EGG_NAME);
}

typedef void (*TradeTextPrintFn)(void *win, const uint8_t *text,
                                 uint16_t tile_start_offset,
                                 uint8_t left, uint8_t top);
#define TRADE_TEXT_INIT_PRINT (ADDR_TEXT_INIT_PRINT | 1u)

static unsigned TradeName_FcArgCount(uint8_t t)
{
    switch (t) {
    case 1u: case 2u: case 3u: case 5u: case 6u: case 8u:
    case 14u: case 15u: case 13u:
    case 0x11u: case 0x12u: case 0x13u: case 0x14u:
        return 1u;
    case 4u:
        return 3u;
    case 11u: case 12u:
        return 2u;
    default:
        return 0u;
    }
}

/* 选宠页名字槽宽按原版 5 个 8px 假名 + 性别设计：
 *   left=1/16（px 8/128）→ 56px；left=8（px 64）→ 64px；
 *   left=23（px 184）→ 48px。
 * 12px 正常字号的 4 字中文 + 性别 = 56px，接在最右列会越过 232 边界；
 * 在调用点按实际串宽把 left 左移 1~3 个 8px 列，保持字号/配色/字形不变。
 * 只对选宠页 0x08047916 这一个调用点生效（TradeName_Print 由跳板 BL 进入）。 */
void TradeName_Print(void *win, const uint8_t *text, uint16_t tile_start_offset,
                     uint8_t left, uint8_t top)
{
    unsigned width = 0u, i = 0u, allowed = 0u;

    if (!text)
        return;
    while (i < 64u) {
        uint8_t c = text[i];
        if (c == 0xFFu)
            break;
        if (c == 0xFCu) {
            if (i + 1u >= 64u)
                break;
            i += 2u + TradeName_FcArgCount(text[i + 1u]);
            continue;
        }
        if (c == 0xF7u && i + 3u < 64u && text[i + 1u] == 0u) {
            width += 12u;
            i += 4u;
            continue;
        }
        width += 8u;
        ++i;
    }
    /* 空串/无法解析的串不改变原调用参数，原样交回原函数。 */
    if (left == 1u || left == 16u)
        allowed = 56u;
    else if (left == 8u)
        allowed = 48u;  /* 左块第二列自身右边框 ~x113；64 会压到边框上 */
    else if (left == 23u)
        allowed = 48u;
    if (allowed && width > allowed) {
        unsigned shift = (width - allowed + 7u) >> 3;
        left = (shift < left) ? (uint8_t)(left - shift) : 0u;
    }
    ((TradeTextPrintFn)(uintptr_t)TRADE_TEXT_INIT_PRINT)(
        win, text, tile_start_offset, left, top);
}

/* ============================================================================
 * 交易确认摘要页名称行（2026-12-15）
 * ----------------------------------------------------------------------------
 * 原函数 @0x08047684：从队伍读原始昵称 + 性别 + "／Ｌｖ" + 等级拼串；首页
 * 名单的 0x080478C8 hook 不经过这里，所以摘要行仍是日文种名。
 * 在唯一调用点 0x0804755C 前接一层：先让原函数完整生成串（保留性别/等级/
 * 蛋等全部分支与原返回长度），再把开头昵称段按中文物种名表替换；自定义
 * 昵称查不到表则原样返回。不修改存档。
 * ========================================================================== */
typedef uint8_t (*TradeSummaryNameOrigFn)(uint8_t *out, uint8_t whichParty,
                                          uint8_t whichPokemon);
typedef uint32_t (*TradeGetMonDataFn)(const void *mon, uint32_t field,
                                      void *out);

#define TRADE_SUMMARY_NAME_ORIG (ADDR_TRADE_SUMMARY_NAME_ORIG | 1u)
#define TRADE_GET_MON_DATA      (ADDR_GET_MON_DATA | 1u)
#define TRADE_PARTY0_BASE       0x03004290u
#define TRADE_PARTY1_BASE       0x030044F0u
#define TRADE_MON_STRUCT_SIZE   100u
#define TRADE_SUMMARY_CAP       40u

uint8_t TradeSummaryName_Build(uint8_t *out, uint8_t whichParty,
                               uint8_t whichPokemon)
{
    uint8_t raw[16];
    uint8_t cn[24];
    uint8_t suffix[TRADE_SUMMARY_CAP];
    const uint8_t *mon;
    uint8_t orig_len;
    unsigned raw_len = 0u, cn_len = 0u, total = 0u, suffix_len, i;

    orig_len = ((TradeSummaryNameOrigFn)(uintptr_t)TRADE_SUMMARY_NAME_ORIG)(
        out, whichParty, whichPokemon);
    if (!out)
        return orig_len;

    mon = (const uint8_t *)(uintptr_t)(
        (whichParty == 0u) ? TRADE_PARTY0_BASE : TRADE_PARTY1_BASE)
        + (uint32_t)whichPokemon * TRADE_MON_STRUCT_SIZE;
    for (i = 0u; i < sizeof(raw); ++i)
        raw[i] = 0xFFu;
    ((TradeGetMonDataFn)(uintptr_t)TRADE_GET_MON_DATA)(mon, 2u, raw);

    if (!TradeMonName_ReplaceInto(raw, cn, sizeof(cn)))
        return orig_len;

    while (raw_len < 10u && raw[raw_len] != 0xFFu)
        ++raw_len;
    while (cn_len < sizeof(cn) && cn[cn_len] != 0xFFu)
        ++cn_len;
    while (total < TRADE_SUMMARY_CAP && out[total] != 0xFFu)
        ++total;
    if (total < raw_len)
        return orig_len;
    suffix_len = total - raw_len;
    if (cn_len + suffix_len + 1u > TRADE_SUMMARY_CAP)
        return orig_len;

    for (i = 0u; i < suffix_len; ++i)
        suffix[i] = out[raw_len + i];
    for (i = 0u; i < cn_len; ++i)
        out[i] = cn[i];
    for (i = 0u; i < suffix_len; ++i)
        out[cn_len + i] = suffix[i];
    out[cn_len + suffix_len] = 0xFFu;
    return (uint8_t)(cn_len + suffix_len);
}
