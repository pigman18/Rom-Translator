; =============================================================================
; [P45] 占位符串分派器重写（StringExpandPlaceholders 的 \01 出口）
;
; 原 0x080046D4（VERIFIED 反汇编）：
;   push {lr}
;   cmp  r0,#0xD ; bhi -> 0x083E9404
;   ldr  r1,=0x081BBA58 ; r0=table[id] ; bl 0x081B1264 (= bx r0, 尾调 handler)
;   返回 r0 = 名字串指针（\01 的 handler 返回 0x02024C04，SB2 日文名）
;
; 这里整段换成 C PlaceholderString_Hook：同一语义，
; 只在返回前把日文预设名映射到 pin 区中文（0x08EC0000）。
; 写档路径（SetPresetPlayerName）不经过本函数，所以存档仍是日文。
; =============================================================================

; 调用方式必须 ARMv4T 合法，且不能破坏 r0（r0 = 占位符 id）：
;   - 用 ldr r0 装函数地址会覆盖 id（实测 id 变成 0x0860F0D1）；
;   - bx r3 thunk = 0x081B126E（ROM 自带，紧挨 0x081B1264 的 bx r0）。
.org TrainerName_01
    push    {lr}
    ldr     r3, =PlaceholderString_Hook + 1   ; +1 = thumb 位
    bl      0x081B126E                        ; bl thunk(bx r3)，r0=id 原样传给 C
    pop     {r1}
    bx      r1
    .pool

; -----------------------------------------------------------------------------
; 战斗占位符 \1A（B_TXT_TRAINER1_NAME）名字出口 0x0811C684：
;   原：ldrh r0,[r2]; lsls r0,r0,#5; ldr r1,=旧 gTrainers+4; adds r4,r0,r1
;       → r4 指向旧表内联日文名（新表已重定位，此处仍读旧表 カゲツ）
;   修：r0 = 原始 trainer id 传给 C（TrainerName_BattlePlaceholder_C 内部
;       读已重定位的基址字面量 0x0811C618 并解引用新表 entry+4），结果放 r4。
;   16B 原地重写：684..68F 为指令，690..693 为 C 地址字面量。
; -----------------------------------------------------------------------------
.org TrainerName_02
    ldrh    r0, [r2]
    ldr     r3, [pc, #8]                      ; literal at 0x0811C690
    bl      0x081B1270                        ; ROM thunk: bx r3
    mov     r4, r0
    b       0x0811C84A
    .word   TrainerName_BattlePlaceholder_C | 1
