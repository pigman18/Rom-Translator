; =============================================================================
; [S09] BUG-35：队伍动作菜单的大地图技能名未汉化
; -----------------------------------------------------------------------------
; 现象（用户截图 2026-12-06）：队伍界面 → 选中宝可梦 →「要做什么？」动作菜单，
; 第一项野外技能仍显示日文「あまいかおり」「いわくだき」；切换时还会残留旧字。
;
; 来源（静态字节实证）：
;   0x0837B36C..0x0837B3D4 是一张 14 项野外技能表，每项 8B：
;     +0 u32 名称指针（指向旧招式名表 0x081CAC8C + move*8）
;     +4 u32 使用函数指针（0x0808778D 等）
;   这些名称指针直指旧 8B 招式名条目，绕过管线对 gMoveNames 的 43 处 stride 重写；
;   旧表仍保留日文（如 0x081CB3BC=あまいかおり、0x081CB454=いわくだき）。
;
; 修法：只改 14 个名称指针，指向已汉化的 stride-32 招式名表：
;   新表 = 0x08EC8AF4 + move*32（与全 ROM 43 处 gMoveNames 引用同一张表）。
;   函数指针/表结构/原版流程一律不动。
; =============================================================================
.org PartyFieldmoveNames_01
    .word 0x08EC8CD4    ; move 15  Cut
.org PartyFieldmoveNames_02
    .word 0x08EC9D74    ; move 148 Fly
.org PartyFieldmoveNames_03
    .word 0x08ECAA14    ; move 249 Rock Smash
.org PartyFieldmoveNames_04
    .word 0x08EC93B4    ; move 70  Strength
.org PartyFieldmoveNames_05
    .word 0x08EC9214    ; move 57  Surf
.org PartyFieldmoveNames_06
    .word 0x08EC8D54    ; move 19  Flash
.org PartyFieldmoveNames_07
    .word 0x08ECAF54    ; move 291 Dive
.org PartyFieldmoveNames_08
    .word 0x08EC9AD4    ; move 127 Waterfall
.org PartyFieldmoveNames_09
    .word 0x08EC9774    ; move 100 Teleport
.org PartyFieldmoveNames_10
    .word 0x08EC9654    ; move 91  Dig
.org PartyFieldmoveNames_11
    .word 0x08ECAF34    ; move 290 Secret Power
.org PartyFieldmoveNames_12
    .word 0x08ECA4F4    ; move 208 Milk Drink
.org PartyFieldmoveNames_13
    .word 0x08EC9BD4    ; move 135 Soft-Boiled
.org PartyFieldmoveNames_14
    .word 0x08ECA7B4    ; move 230 Sweet Scent
