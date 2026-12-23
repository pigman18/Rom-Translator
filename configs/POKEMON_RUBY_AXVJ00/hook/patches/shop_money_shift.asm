; =============================================================================
; [P43] 商店金钱框文字左移 1 列（BUG-17 根因统一：UpdateMoneyWindow）
; -----------------------------------------------------------------------------
; 2026-12-23 根因：
;   旧补丁只改 OpenMoneyWindow 调用 UpdateMoneyWindow 时的 x 入参（0x080B3050
;   adds r1,r6 → movs r1,#0xFF），打开路径文字左移 1 列；但 updatemoneybox
;   与商店扣款都直接调用 UpdateMoneyWindow(amount, 0, 0)，仍用原版 x+6 ⇒
;   更新后的金额比打开时右移 1 列，旧金额首字符残留且「元」顶出右边框。
;
;   UpdateMoneyWindow(0x080B2FF8) 统一负责所有金额框打开/更新绘制：
;     080B2FF8  push {r4,lr}
;     080B2FFA  r4 = x
;     080B3002  movs r1,#0xC0   ; 0xC0<<19 = 6<<24 → left=(x+6)&0xFF
;     080B3006  adds r4, r4, r1
;     080B3008  lsrs r4, r4, #24
;     080B3012  movs r1, #6     ; size
;     080B3016  bl PrintMoneyAmount(amount, 6, x+6, y+1)
;
; 修法：仅把 0x080B3002 的立即数 0xC0 → 0xA0（0xA0<<19 = 5<<24），
;       left=(x+5)&0xFF，所有调用者统一左移 1 列；边框仍由
;       OpenMoneyWindow 的 r6 原值绘制。0x080B3050 恢复原版 adds r1,r6。
;       12px「元」落在 c11+c12 白底，不再压 c13 边框；更新后首列与打开一致。
; =============================================================================

.org MoneyWindowXOffset_01
    mov     r1, #MoneyWindowXOffset
