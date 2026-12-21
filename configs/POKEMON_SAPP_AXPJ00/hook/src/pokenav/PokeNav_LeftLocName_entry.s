@ game.bin: JP PokeNav left location/stats print @ 0x080EC2E0 (r0=sel)
@ 整函数接管：按像素宽度右对齐地点名并覆盖旧列。
    .cpu arm7tdmi
    .syntax unified
    .thumb
    .text
    .align 2

    .global PokeNav_LeftLocName_Hook
    .thumb_func
    .type PokeNav_LeftLocName_Hook, %function
    .extern PokeNav_LeftLocName_hook_C

PokeNav_LeftLocName_Hook:
    push {lr}
    bl PokeNav_LeftLocName_hook_C
    pop {r1}
    bx r1
    .pool

    .size PokeNav_LeftLocName_Hook, .-PokeNav_LeftLocName_Hook
