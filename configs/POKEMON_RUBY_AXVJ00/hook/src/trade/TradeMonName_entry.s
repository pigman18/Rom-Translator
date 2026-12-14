@ =============================================================================
@ TradeMonName_entry.s — Trade Center 队伍列表宝可梦名（2026-12-14）
@
@ 跳板位置见 src/trade/hooks_origin.s：
@   0x080478C8 原 4 条：ldr r3,=gUnknown_03004824 / mov r8,r3 /
@                       ldr r0,[r3] / lsls r1,r6,#1
@ 进入时：
@   sp        = 绘制函数栈
@   r5        = sp+24，已由 StringCopy 写入昵称
@   sp+4      = 原昵称临时缓冲，此时已用完，可作中文输出区
@ 出口：重放 4 条原指令后回 0x080478D0。
@ =============================================================================
    .cpu arm7tdmi
    .text
    .align 2
    .thumb
    .syntax unified
    .global TradeMonName_Hook
    .thumb_func
    .type TradeMonName_Hook, %function

TradeMonName_Hook:
    push {r0, r1, r2, r3, lr}
    sub  sp, #4                 @ 24B total: keep 8-byte alignment for the C call

    movs r0, r5                 @ src = sp_original+24
    add  r1, sp, #28            @ dst = sp_original+4
    movs r2, #24                @ capacity up to sp_original+28
    bl   TradeMonName_ReplaceInto
    cmp  r0, #0
    beq  1f
    add  r5, sp, #28            @ print/append now use the Chinese buffer
1:
    add  sp, #4
    pop  {r0, r1, r2, r3}
    pop  {r3}                   @ original lr
    mov  lr, r3

    @ 重放被跳板覆盖的 4 条
    ldr  r3, =0x03004754        @ gUnknown_03004824
    mov  r8, r3
    ldr  r0, [r3]
    lsls r1, r6, #1

    ldr  r3, =0x080478D1        @ 0x080478D0 | 1 (Thumb)
    bx   r3
    .pool
    .size TradeMonName_Hook, .-TradeMonName_Hook
