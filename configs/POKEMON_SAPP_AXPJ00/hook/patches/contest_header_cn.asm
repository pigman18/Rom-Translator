; ============================================================================
; [华丽大赛结果页标题条] 4 等级 × 5 类别中文（2026-12-14）
; -----------------------------------------------------------------------------
; 实测：JP 标题由 0x080BE9B0 从固定表 0x083A6C94 等拷到 BG2 map 0x0600E000；
;   CN 参考（SHA 84952cc9…）同位置是 12px 字形流。
; 做法：0x080BD3DC 调用点 → 0x081BAD80 包装；先跑原函数，再按
;   gSpecialVar_ContestRank(0x0203839A) / ContestCategory(0x02038398)
;   选 20 组 CN map 之一，并写入 157 个共享 tile。
;   源表：CN ROM 0x08E964B8；源行/列见 scripts/tiles/contest_header_from_cn.py。
; 数据布局：
;   0x08EC1000  20 × 48 halfword map（24 列 × 2 行）
;   0x08EC1800  20 × u32 map 指针（0x08EC1000 + i*96）
;   0x08EC1900  157 × u16 tile 号
;   0x08EC2000  157 × 32B tile 数据
; ============================================================================

; --- 调用点：0x080BD3DC 原 bl 0x080BE9B0 ---
.org ContestHeaderCn_01
    bl 0x081BAD80

; --- 包装：按 rank/category 选 map，写 tile + map ---
.org ContestHeaderCn_02
    push {r4, r5, r6, r7, lr}
    bl 0x080BE9B0                  ; 先跑原版标题绘制
    ldr r0, =0x0203839A            ; rank
    ldrh r0, [r0]
    ldr r1, =0x02038398            ; category
    ldrh r1, [r1]
    lsl r2, r0, #2                 ; rank*4
    add r0, r2, r0                 ; rank*5
    add r0, r0, r1                 ; +category
    lsl r0, r0, #2                 ; *4 (pointer size)
    ldr r2, =0x08EC1800            ; map pointer table
    ldr r7, [r2, r0]               ; selected map

    ldr r0, =0x06000000
    ldr r1, =0x08EC2000            ; shared tile data
    ldr r2, =0x08EC1900            ; tile number list
    mov r3, #0
loop_tile:
    ldrh r4, [r2]
    lsl r4, r4, #5
    add r4, r4, r0
    mov r5, #0
loop_word:
    ldr r6, [r1]
    str r6, [r4]
    add r1, #4
    add r4, #4
    add r5, #1
    cmp r5, #8
    bne loop_word
    add r2, #2
    add r3, #1
    cmp r3, #157
    bne loop_tile

    ldr r0, =0x0600E046            ; row1 col3
    mov r1, r7
    mov r2, #0
loop_map1:
    ldrh r3, [r1]
    strh r3, [r0]
    add r1, #2
    add r0, #2
    add r2, #1
    cmp r2, #24
    bne loop_map1
    add r0, #0x10                  ; row2 col3 = 0x0600E086
    mov r2, #0
loop_map2:
    ldrh r3, [r1]
    strh r3, [r0]
    add r1, #2
    add r0, #2
    add r2, #1
    cmp r2, #24
    bne loop_map2
    pop {r4, r5, r6, r7, pc}
    .pool

; --- 20 组 map / 指针 / tile 号 / tile 数据 ---
.org ContestHeaderCn_03
    .incbin "./assets/contest_header_cn_maps.bin"

.org ContestHeaderCn_04
    .incbin "./assets/contest_header_cn_map_ptrs.bin"

.org ContestHeaderCn_05
    .incbin "./assets/contest_header_cn_dest.bin"

.org ContestHeaderCn_06
    .incbin "./assets/contest_header_cn_tiles.bin"
