; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档99-存档确认框徽章单位被右边框裁切修复-20261217: ; 徽章后缀「个」12px 比日文「こ」8px 宽，原 x+10 落点会压右边框：数字与后缀整组左移 8px（0x080913D0→0x80，0x080913E2→#9），不动窗口边框。
; =============================================================================
; [P40] 存档确认信息框标签：扩大 sub sp + memcpy CopyLen
;
; 日版 PrintSave* 定长 memcpy 进 8B 栈（玩家/时间 CopyLen=7，图鉴=8），
; 重定位 F7 译文含 FF 共 9B → 截断无终止符 → 打印跑飞 + 右屏铺砖。
; 徽章本就 stack=16 / CopyLen=9，不动。
; 详见 docs/research/SAVE_MENU_CORRUPTION.md
;
; [P41] 徽章数后缀「こ」→「个」：
;   池 @0x08091404 改指 SuffixGe；原 memcpy CopyLen=2 只够 `0A FF`，
;   F7「个」需 5B → 扩栈 16→24、后缀落点 sp+12→+16、CopyLen 2→5。
; =============================================================================

; --- 玩家 PrintSavePlayerName：sub #8→#16，CopyLen 7→16，add #8→#16 ---
.org SaveMenu_01
    sub  sp, #16
.org SaveMenu_02
    mov  r2, #16
.org SaveMenu_03
    add  sp, #16

; --- 徽章 PrintSaveBadges：栈/后缀窗 +「个」指针（须在图鉴块之前）---
.org SaveMenu_04
    sub  sp, #24
.org SaveMenu_05
    add  r0, sp, #16
.org SaveMenu_06
    mov  r2, #5
.org SaveMenu_07
    add  sp, #24
.org SaveMenu_08
    .word   SuffixGe

; --- [P42] 徽章数数字 + 后缀「个」左移 1 格 ---
;   「个」是 12px F7 字（2 格宽），沿用原「こ」（8px 1 格）的 x+10 落点会顶到
;   存档框右边框（边框列在 x+12）被裁掉右半笔。数字右对齐点 x+9→x+8、
;   后缀落点 x+10→x+9，整组左移 8px。
.org SaveMenu_09
    mov  r1, #128          ; 原 #144 (0x90)：x+9 → x+8
.org SaveMenu_10
    add  r4, #9            ; 原 #10：后缀 x+10 → x+9

; --- 图鉴 PrintSavePokedexCount ---
.org SaveMenu_11
    sub  sp, #16
.org SaveMenu_12
    mov  r2, #16
.org SaveMenu_13
    add  sp, #16

; --- 时间 PrintSavePlayTime（push@91454；sub/len/add 相对 +2/+12/+3C）---
.org SaveMenu_14
    sub  sp, #16
.org SaveMenu_15
    mov  r2, #16
.org SaveMenu_16
    add  sp, #16
