; =============================================================================
; src/menu/hooks_origin.s — menu 域 ROM 订址桩（armips 专用，main.asm include）
; 逻辑侧: src/menu/Menu_PrintText_entry.s + Menu_PrintText_hook.c
; =============================================================================

; --- [P01b] Menu_PrintText @0x0806F16C 入口：文本源映射 ---
; save 场景玩家名经 Menu_PrintText 打印。本槽只做纯指针替换：
; r1 命中预设名表项地址或整串日文名时换成 pin 区中文串，其余原样返回。
; 绝不调用 TrainerName_RewriteInPlace（会改共享 EWRAM 缓冲，实测全屏损坏）。
; 原版前 8B: push {r4,r5,lr} / sub sp,#4 / adds r5,r0,#0 / adds r3,r1,#0
; 桩重放前 4 条并回 0x0806F174；回滚: 删除本节即恢复原版。
.org TextHooksOrigin_01
    ldr r3, =(Menu_PrintText_Entry | 1)
    bx r3
.pool

