; =============================================================================
; [P13~P16] pokedex unit "Zhi" + badge unit "Ge"
; pokeRS-style: .loadtable + .strn
; AXVJ encodes Han as F7 00 ll tt —— 全仓唯一中文侧载前缀
;  旧版此处用 F9 00，hook 只认 F7 00，导致「只/个」被当作 PCS 画成箭头。）
;
; Dex (append after ConvertIntToFullwidth; was hiragana hiki):
;   0x08090EF0, 0x08090F3C  -> r0 cursor
;   0x08090FAA              -> r4 cursor
; Badge (static string; was hiragana ko @ 0x081BC164, ptr @ 0x080077A0)
; =============================================================================

.loadtable "./patches/unit_charmap.txt"

.org StartMenu_01
.align 2
SuffixZhi:
    .strn "只$"
SuffixGe:
    .strn "个$"

.align 2
AppendPcsAtR0:
    push    {r1-r3}
    mov     r2, #0
AppendPcs_loop:
    ldrb    r3, [r1, r2]
    strb    r3, [r0, r2]
    add     r2, #1
    cmp     r3, #0xFF
    bne     AppendPcs_loop
    pop     {r1-r3}
    bx      lr

.align 2
AppendZhi_R0:
    push    {r1, lr}
    ldr     r1, =SuffixZhi
    bl      AppendPcsAtR0
    pop     {r1, pc}
    .pool

.align 2
AppendZhi_R4:
    push    {r0, r1, lr}
    mov     r0, r4
    ldr     r1, =SuffixZhi
    bl      AppendPcsAtR0
    pop     {r0, r1, pc}
    .pool

; --- dex: three sites append Zhi ---
.org StartMenu_02
    bl      AppendZhi_R0
    nop
    nop
    nop
    nop

.org StartMenu_03
    bl      AppendZhi_R0
    nop
    nop
    nop
    nop

.org StartMenu_04
    bl      AppendZhi_R4
    nop
    nop
    nop
    nop

; --- badge: point to Ge; clear old ko ---
.org StartMenu_05
    .word   SuffixGe

.org StartMenu_06
    .byte   0xFF
    .byte   0xFF

; --- [start menu width] 扩宽 1 列，刚好容纳 4 字「宝可导航」 ---
; 原窗口 left=22,right=29（8 列），文字 left=24，光标 left=23；
; 宝可导航 4 字=48px 需 6 列文字区：窗口 left 22→21（right 29 不变，9 列，
; 贴齐屏幕右缘），光标 23→22，文字 left 24→23（占 col23..28，右框 col29）。
.org StartMenu_Width_01
    mov     r0, #21

.org StartMenu_Width_02
    mov     r1, #23

.org StartMenu_Width_03
    mov     r0, #22
