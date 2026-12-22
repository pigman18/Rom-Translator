@ =============================================================================
@ SpeciesBuff_entry.s — B_BUFF_SPECIES(FD 06)：用 species 查中文名表
@
@ ── 根因（两版同址）─────────────────────────────────────────────────────
@ BattleStringExpandPlaceholders → ExpandBattleTextBuffPlaceholders 的
@ B_BUFF_SPECIES 分支：0x0811CA60 `bl GetSpeciesName`（0x0803B11C）。
@ 原版 GetSpeciesName 从日文固定表 0x081CA354（Ruby）/0x081CA2E4（Sapphire）
@ 按 stride 6 复制，而本项目中文物种名在 0x089CA354（stride 24），
@ 导致 `\0C变身成了\00!` 这类带 FD 06 占位的消息里物种名仍是日文假名。
@
@ ── 修法 ────────────────────────────────────────────────────────────────
@ 只替换战斗文本展开里的这一条 bl：进入 r0=dst（gStringVar1 大缓冲）、
@ r1=species；species 1..411 时从 0x089CA354 + species*24 复制中文名（自带 FF），
@ 其余回退原 GetSpeciesName，存档/其它 GetSpeciesName 调用点不受影响。
@
@ ARCH: 根因=0x0811CA60 B_BUFF_SPECIES 调 GetSpeciesName 读日文表; 已修根因=改调 SpeciesBuff_Hook 从中文表 0x089CA354 取 species*24
@ =============================================================================

    .cpu arm7tdmi
    .text
    .align 2
    .thumb
    .syntax unified

    .global SpeciesBuff_Hook
    .thumb_func
    .type SpeciesBuff_Hook, %function

SpeciesBuff_Hook:
    push {r4, r5, lr}
    adds r4, r0, #0             @ r4 = dst
    adds r5, r1, #0             @ r5 = species

    cmp  r5, #1
    blt  _SB_fallback
    movs r0, #206
    lsls r0, r0, #1             @ 412
    cmp  r5, r0
    bge  _SB_fallback

    ldr  r3, =0x089CA354
    lsls r1, r5, #1
    adds r1, r1, r5             @ species*3
    lsls r1, r1, #3             @ species*24
    adds r3, r3, r1

    movs r1, #0
_SB_copy:
    cmp  r1, #24
    bge  _SB_done
    ldrb r0, [r3, r1]
    strb r0, [r4, r1]
    adds r1, #1
    cmp  r0, #255
    bne  _SB_copy
    b    _SB_done

_SB_fallback:
    adds r0, r4, #0
    adds r1, r5, #0
    ldr  r3, =0x0803B11D        @ ★ |1
    bl   _SB_bx_r3

_SB_done:
    pop  {r4, r5}
    pop  {r0}
    bx   r0

_SB_bx_r3:
    bx   r3

    .align 2
    .size SpeciesBuff_Hook, .-SpeciesBuff_Hook
