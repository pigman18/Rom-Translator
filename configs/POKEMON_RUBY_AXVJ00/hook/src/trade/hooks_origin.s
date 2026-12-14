; =============================================================================
; Trade Center homepage private OAM text buffers (2026-12-14)
; After the screen-local text renderer returns at 0x080450D6, before pointer
; array/sheet/sprite creation. Only the private EWRAM copies are replaced.
; Hook after the private OBJ text buffers are rendered, before sprite sheets.
; ldr r3,[pc,#0] at 0x080450DA reads the aligned word at 0x080450DC,
; so the entry address literal must sit there (not at 0x080450DE).
; DIAGNOSTIC: disabled while isolating a link-flow regression.
; .org 0x080450DA
;     .dh 0x4B00
; .org 0x080450DC
;     .dh (TradeHomeOam_Entry | 1) & 0xFFFF
;     .dh ((TradeHomeOam_Entry | 1) >> 16) & 0xFFFF

; =============================================================================
; Trade Center 队伍列表宝可梦名（2026-12-14）
; -----------------------------------------------------------------------------
; 真正的列表绘制循环（日版反汇编，已核对）：
;   0x080478B8  bl StringCopy          ; 昵称 -> sp+24 (r5)
;   0x080478C8  ldr r3, =gUnknown_03004824  ; ← 跳板覆盖从这里开始
;   0x080478CA  mov r8, r3
;   0x080478CC  ldr r0, [r3]
;   0x080478CE  lsls r1, r6, #1
;   0x080478D0  ...                     ; ← hook 回到这里
; 进入时 r5 = sp+24，昵称已复制；hook 把中文写进 sp+4 并改 r5。
; 0x08047560 属于 sub_8049DE0 状态机分支，不是列表，已不再使用。
; =============================================================================
.org 0x080478C8
    .dh 0x4B00
.org 0x080478CC
    .dh (TradeMonName_Hook | 1) & 0xFFFF
    .dh ((TradeMonName_Hook | 1) >> 16) & 0xFFFF
