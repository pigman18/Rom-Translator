@ =============================================================================
@ TradeOam_entry.s — Trade Center 选宠页 OAM 标签文字（2026-12-14）
@
@ 挂在真正的 OAM 文本函数 sub_804ACD8 @ 0x0804806C 入口。
@ 原函数前 8 字节：
@   0x0804806C  B570  push {r4,r5,r6,lr}
@   0x0804806E  B089  sub  sp,#36
@   0x08048070  1C05  adds r5,r0,#0
@   0x08048072  1C0E  adds r6,r1,#0
@   0x08048074  ...   lsls r2,r2,#24
@
@ C 逻辑：TradeOam_RenderCn(src, dest, size) 只接管 F7 中文串/预设训练家名；
@ 返回 0 时完整重放原函数序言并回到 0x08048074，原逻辑不变。
@ =============================================================================
    .cpu arm7tdmi
    .text
    .align 2
    .thumb
    .syntax unified
    .global TradeOam_Render_Hook
    .thumb_func
    .type TradeOam_Render_Hook, %function

TradeOam_Render_Hook:
    push {r0, r1, r2, r3, lr}   @ [sp]=r0,r1,r2,r3,lr（低地址起）
    sub  sp, #4                 @ 24B，保持调用 C 的栈对齐
    ldr  r0, [sp, #4]           @ 原 r0 = src
    ldr  r1, [sp, #8]           @ 原 r1 = dest
    ldr  r2, [sp, #12]          @ 原 r2 = size
    bl   TradeOam_RenderCn
    cmp  r0, #0
    bne  1f

    @ 非目标串：恢复全部入参/返回地址，重放被覆盖的 4 条原指令。
    add  sp, #4
    pop  {r0, r1, r2, r3}
    pop  {r3}
    mov  lr, r3
    push {r4, r5, r6, lr}       @ 0x0804806C
    sub  sp, #36                @ 0x0804806E
    adds r5, r0, #0             @ 0x08048070
    adds r6, r1, #0             @ 0x08048072
    ldr  r3, =0x08048075        @ 0x08048074 | 1（Thumb）
    bx   r3

1:  @ 已处理：直接返回原调用者（函数返回 void，不保留 r0）。
    add  sp, #4
    pop  {r0, r1, r2, r3}
    pop  {pc}

    .pool
    .size TradeOam_Render_Hook, .-TradeOam_Render_Hook

@ =============================================================================
@ 底层单字节 OAM 文本渲染器 0x080925BC（由 0x0804806C 与 trainer name 调用）
@ 原序言前 8 字节：
@   0x080925BC  B5F0  push {r4,r5,r6,r7,lr}
@   0x080925BE  4647  mov  r7,r8
@   0x080925C0  B480  push {r7}
@   0x080925C2  B084  sub  sp,#16
@   0x080925C4  ...   adds r4,r0,#0
@ 这是 trainer name / cancel 直接进 OAM 的入口；F7 中文或预设训练家名统一
@ 交给 TradeOam_RenderCnRawHook（仅 Trade 私有缓冲命中），其余串原样回放。
@ =============================================================================
    .global TradeOam_Render_RawHook
    .thumb_func
    .type TradeOam_Render_RawHook, %function

TradeOam_Render_RawHook:
    push {r0, r1, r2, r3, lr}
    sub  sp, #4
    ldr  r0, [sp, #4]           @ 原 r0 = src
    ldr  r1, [sp, #8]           @ 原 r1 = dest
    movs r2, #0
    bl   TradeOam_RenderCnRawHook
    cmp  r0, #0
    bne  2f

    add  sp, #4
    pop  {r0, r1, r2, r3}
    pop  {r3}
    mov  lr, r3
    push {r4, r5, r6, r7, lr}   @ 0x080925BC
    mov  r7, r8                 @ 0x080925BE
    push {r7}                   @ 0x080925C0
    sub  sp, #16                @ 0x080925C2
    ldr  r3, =0x080925C5        @ 0x080925C4 | 1（Thumb）
    bx   r3

2:  add  sp, #4
    pop  {r0, r1, r2, r3}
    pop  {pc}

    .pool
    .size TradeOam_Render_RawHook, .-TradeOam_Render_RawHook

@ =============================================================================
@ TradeName_Print_Entry — 选宠页名字打印包装入口（ROM 跳板先 mov r12,r3）。
@ 进入：r0=win r1=text r2=tile_offset r3=left（由前跳板从 r12 还原），
@       [sp]=top（原调用者栈顶），lr=0x0804791B（返回循环）。
@ 保存 r4/lr 后以合法 AAPCS 5 参数调用 TradeName_Print；它内部会再调用
@ 原始 Text_InitWindowAndPrintText。返回时恢复 r4 并跳回原 LR。
@ =============================================================================
    .global TradeName_Print_Entry
    .thumb_func
    .type TradeName_Print_Entry, %function
TradeName_Print_Entry:
    push {r4, lr}
    mov  r3, r12
    ldr  r4, [sp, #8]           @ 原第 5 参数 top（push 前在 [sp]）
    sub  sp, #8
    str  r4, [sp]               @ 给 TradeName_Print 的第 5 参数槽
    bl   TradeName_Print
    add  sp, #8
    pop  {r4, pc}

    .pool
    .size TradeName_Print_Entry, .-TradeName_Print_Entry
