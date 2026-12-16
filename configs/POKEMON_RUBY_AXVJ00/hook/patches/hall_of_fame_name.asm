; =============================================================================
; 殿堂（Hall of Fame）宝可梦信息行物种名接入中文表
;
; JP 0x0813DEDE `bl 0x0806F16C`：
;   HallOfFame_PrintMonInfo 的第三段打印（r0=sp 串：'/' + 日文物种名 +
;   性别/空格 + FF，r1=列、r2=行）。原函数按日文表 0x081CA354 stride6 拼串，
;   中文产物下仍显示日文假名。
; 修：call site 改跳本跳板 -> C Hook 按斜杠后日文原名反查同一物种索引，
;     用中文表 0x089CA354 (stride24) 的 F7 串替换物种名，保留 /、性别与位置。
;
; 跳板放 0x081B50E0..50E3（4B 原版全零空洞）；
; 目标字面量放 0x081B50EC..50EF（4B 原版全零空洞）。
; 0x081B50E4..50EB 为既有 StrEndUnlim_Tramp，0x081B50F0 起为既有跳板，不碰。
; =============================================================================
.org 0x0813DEDE
    bl HallOfFame_SpeciesLine_Tramp

.org 0x081B50E0
HallOfFame_SpeciesLine_Tramp:
    ldr r3, [pc, #8]                ; PC=(0x081B50E4)&~3 + 8 = 0x081B50EC
    bx  r3
.org 0x081B50EC
    .word HallOfFame_SpeciesLine_C | 1
