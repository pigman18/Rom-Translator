; =============================================================================
; src/contest/hooks_origin.s — 华丽大赛结果页订址桩
;
; BUG-57 底部提示条（JP sub_80C3158 @0x080BE364）：
;   - 0x080BE40E 原 bl StringLength（字节数当列数）→ ContestResult_GetCols
;   - 0x080BE678 原居中函数（112 - 4*StringLength）→ ContestResult_GetBannerX
;   两条都在 JP 函数体内，5 个结果阶段调用点共用。
;
; BUG-58/59 四行选手名（JP sub_80C226C @0x080BD49C）：
;   入口整体替换为 ContestResult_PrintRow（C 内复刻原两次打印几何）。
; =============================================================================

.org 0x080BE40E
    bl 0x081B5068

; 8B 跳板：0x081B5068 位于原版 355B 全零空洞内、battle 的 0x5060/0x5070
; 两个跳板之间，未被其它 .org 占用。直 bl 到 game.bin 超出 ±4MB。
.org 0x081B5068
ContestResult_GetCols_Tramp:
    ldr r3, =(ContestResult_GetCols | 1)
    bx r3
    .pool

.org 0x080BE678
    ldr r3, =(ContestResult_GetBannerX | 1)
    bx r3
    .pool

.org 0x080BD49C
    ldr r3, =(ContestResult_PrintRow | 1)
    bx r3
    .pool
