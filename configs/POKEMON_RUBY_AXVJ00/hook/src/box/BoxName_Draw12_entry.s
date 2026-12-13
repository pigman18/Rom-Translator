@ =============================================================================
@ src/box/BoxName_Draw12_entry.s — 盒子名绿条渲染调用点的跳板
@ -----------------------------------------------------------------------------
@ patches/pcbox_boxname.asm 把 0x08096D8C..0x08096D93（8B）换成 ldr+bx 桩：
@   0x08096D8C  movs r2,#0
@   0x08096D8E  movs r3,#0
@   0x08096D90  bl 0x080925BC      ; 原版 8px 单字节字形渲染（前 2B 也被覆盖）
@ 本桩：
@   1) r0=name(0x020020C0), r1=dest(0x020002FA) 已由调用方设好；
@   2) bl BoxName_Draw12_C：12px 中文或原样回退；
@   3) 跳回 0x08096D94（ldr r0,[sp,#0x28] 仍在，随后 bl 0x080021C4）。
@ =============================================================================
    .cpu arm7tdmi
    .syntax unified
    .thumb
    .text
    .align 2

    .global BoxName_Draw12_Entry
    .thumb_func
    .type BoxName_Draw12_Entry, %function
    .extern BoxName_Draw12_C

BoxName_Draw12_Entry:
    push {lr}
    bl BoxName_Draw12_C
    pop {r0}

    ldr r3, =(0x08096D94 | 1)
    bx r3
    .pool

    .size BoxName_Draw12_Entry, .-BoxName_Draw12_Entry
