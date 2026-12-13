; ============================================================================
; [华丽大赛结果页标题条] CN map/tile 替换（2026-12-14）
; -----------------------------------------------------------------------------
; 实测：JP 标题由 0x080BE9B0 从固定表 0x083A6CB0 等拷到 BG2 map 0x0600E000；
;   CN 参考（SHA 84952cc9…）同位置是 12px 字形流，不能按单字 8px tile 拼。
; 做法：调用点 0x080BD3DC 改为 0x081BADF0；包装先跑原函数，再用 CN 参考
;   帧（347）的 row1/2 col3..23 共 42 个 halfword 覆盖标题 map，并把被引用
;   的 42 个唯一 tile 数据写到 0x06000000 + tile*32。
;   tile 数据放 0x09FF0000（产物 32MB 区内，实测全 FF）。
; 生成脚本：scripts/tiles/contest_header_from_cn.py
; ============================================================================

; --- 调用点：0x080BD3DC 原 bl 0x080BE9B0 ---
.org 0x080BD3DC
    bl 0x081BADF0

; --- 包装 + CN map/tile 写入 ---
.org 0x081BADF0
    push {r4, r5, r6, r7, lr}
    bl 0x080BE9B0                  ; 先跑原版标题绘制
    ; 只对 Normal(0) + Cool(0) 应用 CN 标题；其它等级/类别保留原版日文
    ldr r0, =0x0203839A
    ldrh r0, [r0]
    cmp r0, #0
    bne contest_header_done
    ldr r0, =0x02038398
    ldrh r0, [r0]
    cmp r0, #0
    bne contest_header_done

    ldr r0, =0x06000000
    ldr r1, =0x09FF0000            ; CN tile 数据
    ldr r2, =contest_header_dest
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
    cmp r3, #42
    bne loop_tile

    ldr r0, =0x0600E046            ; row1 col3
    ldr r1, =contest_header_map
    mov r2, #0
loop_map1:
    ldrh r3, [r1]
    strh r3, [r0]
    add r1, #2
    add r0, #2
    add r2, #1
    cmp r2, #21
    bne loop_map1
    add r0, #0x16                  ; row2 col3 = 0x0600E086
    mov r2, #0
loop_map2:
    ldrh r3, [r1]
    strh r3, [r0]
    add r1, #2
    add r0, #2
    add r2, #1
    cmp r2, #21
    bne loop_map2
contest_header_done:
    pop {r4, r5, r6, r7, pc}
    .pool

    .align 2
contest_header_dest:
    .incbin "./assets/contest_header_cn_dest.bin"
contest_header_map:
    .incbin "./assets/contest_header_cn_map.bin"

; --- CN tile 数据（0x09FF0000 空闲区）---
.org 0x09FF0000
    .incbin "./assets/contest_header_cn_tiles.bin"
