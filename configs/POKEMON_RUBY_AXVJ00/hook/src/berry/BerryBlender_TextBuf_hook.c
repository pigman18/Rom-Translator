/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档91-树果搅拌机正式搅拌与完成异常场景-20261216: // gBerryBlenderData 内联 stringVar 仅 51B，中文完成提示 82B 会覆盖后续字段并触发全屏乱飘；必须改用外部缓冲 0x0203FD40（192B 恒零区）。
 * 文档91-树果搅拌机正式搅拌与完成异常场景-20261216: // 不改 BerryBlenderData 字段偏移、不改 BG 仿射/卷动寄存器。
 */
#include <stdint.h>
#include "game.h"

/*
 * BerryBlender_TextBuf_hook.c — 树果搅拌机完成提示改写到独立大缓冲
 *
 * 根因（实测 JP 帧转储 + 反汇编）：
 *   gBerryBlenderData 位于 EWRAM 0x02018000；内联 stringVar 缓冲在
 *   0x020180A1..0x020180D3（51B），其后紧接 gameFrameTime(0xD4)、
 *   framesToWait(0xD8)、field_134..field_13E/140/142/144/146/148/14B、
 *   scores/playerPlaces 与 BgAffineDstData(0x110..0x11F)。
 *   日文文本 1B/字时成串不超过 51B；汉化后 F7 文本 4B/字，
 *   Blender_PrintMadePokeblockString 输出的「宝可方块完成了」消息达
 *   81B+FF，写出缓冲后覆盖 field_142（缩放）与 field_144/146（BG 卷动）
 *   等字段；随后每帧 sub_8051474 用被污染字段重算仿射矩阵、
 *   VBlank 写 BG 卷动寄存器，导致完成后全屏乱飘、文本尾部被实时改写。
 *
 * 修法：把 0x0804F210 的 Blender_PrintMadePokeblockString 调用目标改为
 *   外部 192B 缓冲 0x0203FD40（0x0203FC00..0x0203FDFF 实证恒零区，
 *   FD31..FDFF 未被引擎/界面 hook 占用），并在 0x0804F21C 的取文本指针处
 *   返回同一缓冲。不改 BerryBlenderData 字段偏移，也不改 BG 寄存器。
 */
#define BERRY_BLENDER_MADE_STRING ADDR_BERRY_BLENDER_MADE_STRING
#define BERRY_BLENDER_STRBUF      0x0203FD40u

typedef void (*BerryMadeStringFn)(void *pokeblock, uint8_t *dst);

void BerryBlender_MadeDst_C(void *pokeblock, uint8_t *dst_unused)
{
    (void)dst_unused;
    ((BerryMadeStringFn)(BERRY_BLENDER_MADE_STRING | 1u))(
        pokeblock, (uint8_t *)(uintptr_t)BERRY_BLENDER_STRBUF);
}

uint8_t *BerryBlender_PrintPtr_C(void)
{
    return (uint8_t *)(uintptr_t)BERRY_BLENDER_STRBUF;
}
