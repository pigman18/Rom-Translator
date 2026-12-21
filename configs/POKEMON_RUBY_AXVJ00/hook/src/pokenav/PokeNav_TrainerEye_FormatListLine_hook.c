/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档101: 名字列按 `GetStringWidth` 动态夹取：`min_col=class_w+8`、`max_col=124-name_w`，默认 88；列表与红条标题共用该行缓冲。
 * 文档120: 名字以整行 `LINE_FIT_PX=124` 右对齐；用 8px 空格与 12px 空字形 token `F7 00 1E AB`（槽 `0x1BAB` 当前全零）组合 `8a+12b` 实现 4px 步进；保留 `CLASS_GAP_PX=8` 与 `LINE_COL_PX=120` 尾部补齐。
 */
/* PokeNav_TrainerEye_FormatListLine_hook — 训练家之眼列表行拼接。
 *
 * origin（AXVJ @ 0x080F228C）：
 *   dest[0]=0x00;
 *   StringCopyPad(class, fill=0x00, width=10);
 *   StringCopyPad(name,  fill=0x00, width=5);   // 汉化盘已改指针+width=0x15
 *
 * 日文 1B≈1 格：短职业靠尾部 0x00 垫出与名字的列缝。
 * F7 一字 4B：长职业耗尽 width=10 后不再垫 →「香氛姐姐弥生」粘连。
 *
 * 本钩：完整拷职业后按 GetStringWidth 把名字右对齐到 LINE_FIT_PX（124px）：
 * 按目标右端反推名字起点，用 8px 空格与 12px 空字形 token 补齐到任意 4px
 * 步进（右端精确对齐）；职业与名字之间至少保留 CLASS_GAP_PX。缓冲仍写
 * 调用方 dest（blk+0x878C 起至下一字段约 64B 可用）。
 */
#include "game.h"

typedef void (*string_fill_t)(uint8_t *dest, uint32_t fill, uint32_t n);

/* 原函数字面量池（入口被钩后池仍在；译管线改表基址） */
#define LIT_REG_OFF      ADDR_TE_FORMAT_LIT_REG_OFF
#define LIT_TRAINERS     ADDR_TE_FORMAT_LIT_TRAINERS
#define LIT_COUNT_OFF    ADDR_TE_FORMAT_LIT_COUNT_OFF
#define LIT_CLASSES      ADDR_TE_FORMAT_LIT_CLASSES

#define CLASS_STRIDE     0x2Cu
#define TRAINER_STRIDE   0x20u
/* 右栏约 (13..28)×8px；整行垫满才能靠空格/Blank 短清长 */
#define LINE_COL_PX      120u
/* 红条标题宽 128px / 列表行可用约 136px；整行（含前导空格）留 4px 边距，
 * 名字右对齐到该右端；职业超宽时以 CLASS_GAP_PX 为最小间隔。 */
#define LINE_FIT_PX      124u
#define CLASS_GAP_PX     8u
#define NAME_MAX_BYTES   48u
#define LINE_MAX         60u
#define EMPTY_SPACES     0x20u /* 原 0x11；加长以免短清长残 */

static unsigned copy_pcs(uint8_t *dst, unsigned di, const uint8_t *src,
                         unsigned cap)
{
    unsigned n;

    if (!src)
        return di;
    for (n = 0u; n < 48u && di + 1u < cap; n++) {
        uint8_t c = src[n];

        if (c == 0xFFu)
            break;
        if (c == 0xF7u && n + 3u < 48u && src[n + 1u] == 0x00u &&
            di + 4u < cap) {
            dst[di++] = 0xF7;
            dst[di++] = 0x00;
            dst[di++] = src[n + 2u];
            dst[di++] = src[n + 3u];
            n += 3u;
        } else {
            dst[di++] = c;
        }
    }
    return di;
}

void PokeNav_TrainerEye_FormatListLine_hook_C(uint8_t *dest, uint32_t index)
{
    uint8_t *blk;
    uint16_t count;
    uint16_t trainer_id;
    uint8_t *reg;
    uint8_t *trainer;
    const uint8_t *class_str;
    const uint8_t *name_str;
    unsigned class_w;
    unsigned name_w;
    unsigned name_col;
    unsigned min_col;
    uint8_t *class_base;
    uint8_t *trainer_base;
    unsigned di;
    string_fill_t fill = (string_fill_t)(ADDR_STRING_FILL | 1u);

    index &= 0xffffu;
    if (!dest)
        return;

    blk = *(uint8_t **)(uintptr_t)ADDR_POKENAV_BLK_PTR;
    count = *(uint16_t *)(void *)(blk + *(uint32_t *)(uintptr_t)LIT_COUNT_OFF);
    if (index >= count) {
        fill(dest, 0u, EMPTY_SPACES);
        return;
    }

    reg = blk + *(uint32_t *)(uintptr_t)LIT_REG_OFF + (index * 8u);
    trainer_id = *(uint16_t *)(void *)reg;
    trainer_base =
        (uint8_t *)(uintptr_t)(*(uint32_t *)(uintptr_t)LIT_TRAINERS);
    trainer = trainer_base + ((uint32_t)trainer_id * TRAINER_STRIDE);
    class_base =
        (uint8_t *)(uintptr_t)(*(uint32_t *)(uintptr_t)LIT_CLASSES);
    class_str = class_base + ((uint32_t)trainer[1] * CLASS_STRIDE);
    name_str = *(const uint8_t *const *)(void *)(trainer + 4);

    di = 0u;
    dest[di++] = 0x00; /* 前导空格 */
    dest[di] = 0xFF;
    di = copy_pcs(dest, di, class_str, LINE_MAX);
    dest[di] = 0xFF;

    /* 名字右对齐：目标右端 LINE_FIT_PX，反推名字起点。空格 8px 只能落在
     * 8px 网格；为精确补齐 4px 相位差，必要时插入中文字库未映射空槽
     * F7 00 1E AB（0x1BAB，12px 空字模），8a+12b 可达任意 4px 步进。
     * 职业与名字间至少保留 CLASS_GAP_PX；超长组合回退到最小间隔。 */
    class_w = GetStringWidth(dest, LINE_MAX);
    name_w = GetStringWidth(name_str, NAME_MAX_BYTES);
    min_col = class_w + CLASS_GAP_PX;
    name_col = (LINE_FIT_PX > name_w) ? (LINE_FIT_PX - name_w) : min_col;
    if (name_col < min_col)
        name_col = min_col;
    if (name_col > class_w) {
        unsigned delta = name_col - class_w;
        unsigned units = delta >> 2; /* 4px 单位；宽度均为 4px 倍数 */

        if ((units & 1u) != 0u && di + 5u < LINE_MAX) {
            dest[di++] = 0xF7u;
            dest[di++] = 0x00u;
            dest[di++] = 0x1Eu;
            dest[di++] = 0xABu;
            dest[di] = 0xFFu;
            units -= 3u;
        }
        while (units >= 2u && di + 2u < LINE_MAX) {
            dest[di++] = 0x00u;
            dest[di] = 0xFFu;
            units -= 2u;
        }
    }

    di = copy_pcs(dest, di, name_str, LINE_MAX);
    /* 名后继续垫 0x00 到整行宽：配合 ListRedraw 行 Blank，避免短名留长名尾 */
    while (GetStringWidth(dest, LINE_MAX) < LINE_COL_PX &&
           di + 2u < LINE_MAX) {
        dest[di++] = 0x00;
        dest[di] = 0xFF;
    }
    if (di < LINE_MAX)
        dest[di] = 0xFF;
    else
        dest[LINE_MAX - 1u] = 0xFF;
}
