; =============================================================================
; Trade Center 选宠页 OAM 标签文字（2026-12-14）
; -----------------------------------------------------------------------------
; 真正的 OAM 文本函数是 sub_804ACD8 @ 0x0804806C（日版反汇编）：
;   - 0x08047DAC 是主消息窗的绘制路径，不是本页 OAM 标签；
;   - 0x0804806C 把单字节 8px 字符裁成每 4 个一组，经 0x080925BC 写进
;     32x16 的 OAM tile buffer，绕过 PrintNextChar；
;   - 因此原指针表被流水线译成 F7 串后会显示成残字，必须在本函数入口
;     对 F7 串改用 12px 文本引擎重排。
; 入口的 C 逻辑/Trampoline 详见 src/trade/TradeOam_entry.s + TradeOam_hook.c。
; =============================================================================
.org TradeHooksOrigin_01
    ldr r3, =(TradeOam_Render_Hook | 1)
    bx r3
.pool

; 0x0804806C 只覆盖 prompt；trainer name/cancel 直接调 0x080925BC。
; 同一个适配函数在 0x080925BC 入口再接管 F7 与已登记预设名。
.org TradeHooksOrigin_02
    ldr r3, =(TradeOam_Render_RawHook | 1)
    bx r3
.pool

; 选宠页名字打印：只在串宽超出槽位时左移 left 参数（12px 4字+性别在
; 最右列 56px > 48px；左移1列=8px 后落回原版右边界内）。换字号/改
; PrintNextChar 都不需要。其余窗口不经过此调用点。
.org TradeHooksOrigin_03
    bl TradeName_Print_Tramp

; 0x081B5095 是 EggNameChs（0x081B5090 起 5B）之后、文档记录的
; 0x081B4FD9 355B 空洞内剩余 11B 连续 00，前后跳板都未占到此段。
; 保存 left 到 r12（r3 要拿来跳转，不能用 ldr r3/ bx r3 直接尾跳）。
.org TradeHooksOrigin_04
TradeName_Print_Tramp:
    mov r12, r3
    ldr r3, =(TradeName_Print_Entry | 1)
    bx r3
    .pool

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
.org TradeHooksOrigin_05
    .dh 0x4B00
    .dh 0x4718
.org TradeHooksOrigin_06
    .dh (TradeMonName_Hook | 1) & 0xFFFF
    .dh ((TradeMonName_Hook | 1) >> 16) & 0xFFFF

; =============================================================================
; Trade 摘要确认页名称行（2026-12-15）
; -----------------------------------------------------------------------------
; 0x0804755C 原为 bl sub_804A2B4（拼 nickname+性别+／Ｌｖ+等级）。新跳板放
; 0x081B50D8（原版/FontType1Map 前空洞里的 8B 连续 00，0x081B50E0 party 钩之前）。
; 该调用点只用于摘要页名称行；其余窗口/首页名单不经过。
; =============================================================================
.org TradeHooksOrigin_07
    bl TradeSummaryName_Tramp

.org TradeHooksOrigin_08
TradeSummaryName_Tramp:
    ldr r3, =(TradeSummaryName_Build | 1)
    bx r3
    .pool
