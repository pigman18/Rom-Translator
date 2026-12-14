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

#define JP_NAME_TABLE  ((const uint8_t *)(uintptr_t)0x081CA354u)
#define CN_NAME_TABLE  ((const uint8_t *)(uintptr_t)0x089CA354u)
#define EGG_NAME       ((const uint8_t *)(uintptr_t)0x081B5100u)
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
