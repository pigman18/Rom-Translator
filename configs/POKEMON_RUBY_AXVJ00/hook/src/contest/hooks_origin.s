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

.org ContestHooksOrigin_01
    bl 0x081B5068

; 8B 跳板：0x081B5068 位于原版 355B 全零空洞内、battle 的 0x5060/0x5070
; 两个跳板之间，未被其它 .org 占用。直 bl 到 game.bin 超出 ±4MB。
.org ContestHooksOrigin_02
ContestResult_GetCols_Tramp:
    ldr r3, =(ContestResult_GetCols | 1)
    bx r3
    .pool

.org ContestHooksOrigin_03
    ldr r3, =(ContestResult_GetBannerX | 1)
    bx r3
    .pool

.org ContestHooksOrigin_04
    ldr r3, =(ContestResult_PrintRow | 1)
    bx r3
    .pool

; ── 比赛舞台选手卡片名字（2026-12-15）────────────────────────────────────
; 0x080A9F98 PrintContestantTrainerNameWithColor / 0x080AA028 MonNameWithColor
.org ContestHooksOrigin_05
    ldr r3, =(ContestCard_TrainerWithColor | 1)
    bx r3
    .pool

.org ContestHooksOrigin_06
    ldr r3, =(ContestCard_MonWithColor | 1)
    bx r3
    .pool

; ── 比赛流程名字直拷（2026-12-15）──────────────────────────────────────
; 流水线把 gContestOpponents.nickname 折成 FF 00+指针，trainerName 仍是日文；
; 比赛内 19 处 StringCopy(gStringVarX, gContestMons[i].nickname/trainerName)
; （原 17 处 + 补挂 0x080A8FD0/0x080A8FDA）改为统一走 ContestNameCopy
; （按 src 偏移解析 CN 名；玩家未折叠昵称原样放行，交 PlaceholderString_Hook
; 按 species 映射）。跳板放 0x081B5078 原版全 0 空洞。
.org ContestHooksOrigin_07
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_08
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_09
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_10
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_11
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_12
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_13
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_14
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_15
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_16
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_17
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_18
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_19
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_20
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_21
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_22
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_23
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_24
    bl ContestNameCopy_Tramp
.org ContestHooksOrigin_25
    bl ContestNameCopy_Tramp

.org ContestHooksOrigin_26
ContestNameCopy_Tramp:
    ldr r3, =(ContestNameCopy | 1)
    bx r3
    .pool
