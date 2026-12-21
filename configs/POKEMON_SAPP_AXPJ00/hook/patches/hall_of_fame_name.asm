; =============================================================================
; 殿堂（Hall of Fame）宝可梦信息行物种名接入中文表
;
; JP 0x0813DEDE `bl 0x0806F170`：
;   HallOfFame_PrintMonInfo 的第三段打印（r0=sp 串：'/' + 日文物种名 +
;   性别/空格 + FF，r1=列、r2=行）。原函数按日文表 0x081CA2E4 stride6 拼串，
;   中文产物下仍显示日文假名。
; 修：call site 改跳本跳板 -> C Hook 按斜杠后日文原名反查同一物种索引，
;     用中文表 0x089CA354 (stride24) 的 F7 串替换物种名，保留 /、性别与位置。
;
; 跳板放 0x081B5070..50E3（4B 原版全零空洞）；
; 目标字面量放 0x081B507C..50EF（4B 原版全零空洞）。
; 0x081B5074..50EB 为既有 StrEndUnlim_Tramp，0x081B5080 起为既有跳板，不碰。
; =============================================================================
.org HallOfFameName_01
    bl HallOfFame_SpeciesLine_Tramp

.org HallOfFameName_02
HallOfFame_SpeciesLine_Tramp:
    ldr r3, [pc, #8]                ; PC=(0x081B5074)&~3 + 8 = 0x081B507C
    bx  r3
.org HallOfFameName_03
    .word HallOfFame_SpeciesLine_C | 1

; -----------------------------------------------------------------------------
; 昵称段：同函数 0x0813DDDC `bl 0x0806F170`（第二段打印，r0=昵称栈串）。
; 主存档默认日文昵称（キノココ/タクシー?/タマゴ 等）在中文表反查后换成中文；
; 自定义英文昵称反查不中保持原名。
; 跳板放 0x081B4FEC..505F（4B 原版全零洞），字面量放 0x081B510C..517F
; （4B 原版全零洞）；PC=0x081B4FF0 + #284 = 0x081B510C。
; -----------------------------------------------------------------------------
.org HallOfFameName_04
    bl HallOfFame_NickLine_Tramp

.org HallOfFameName_05
HallOfFame_NickLine_Tramp:
    ldr r3, [pc, #284]
    bx  r3
.org HallOfFameName_06
    .word HallOfFame_NickLine_C | 1
