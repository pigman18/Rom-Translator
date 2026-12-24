; =============================================================================
; [P43] 金额文字统一左移 1 列（PrintMoneyAmount 根因；修复钱包/结账价格）
; -----------------------------------------------------------------------------
; JP Pokeruby PrintMoneyAmount(0x080B2FB4) 的金额排版：
;   1) ConvertIntToDecimalStringN(gStringVar1, amount, RIGHT_ALIGN, size)
;      把金额填成 size 个字符（右侧对齐）；
;   2) Menu_PrintText(FD 02 B7 → "{STR_VAR1}円/元", x, y)
;      合计 size+1 个 8px 字（size=6 时 7 字 = 56px），x 是起始列。
;
; 中文字库的「元」为 12px（原版「円」8px），整串多 4px；
;   - 钱包/沙湖：UpdateMoneyWindow(0x080B2FF8) 调 PrintMoneyAmount(amount,6,x+6,y+1)，
;     OpenMoneyWindow 与 ScrCmd_updatemoneybox/商店扣款都走这里；
;   - 商店结账数量窗：Shop_DisplayPriceInCheckoutWindow 调
;     PrintMoneyAmount(total,6,6,11)，原版 x=6 时「元」压到 col13 右边框。
; 只补单条调用路径会再次出现打开/更新不一致，因此改在 PrintMoneyAmount
; 把 Menu_PrintText 的 left 统一 -1 列（x=5）：
;   080B2FBA  r8 = amount
;   080B2FBC  r4 = size
;   080B2FBE  r5 = x
;   080B2FC0  r6 = y
;   080B2FCE  r0 = gStringVar1; r1 = amount; r2 = 1; r3 = size
;   080B2FD6  bl ConvertIntToDecimalStringN
;   080B2FDA  r0 = 0x083EA0E3 ("{STR_VAR1}円")
;   080B2FDC  adds r1, r5, #0    ; ← 这里改成 sub r1, r5, #1
;   080B2FDE  r2 = y; 080B2FE0 bl Menu_PrintText
; 两版共 4 个 PrintMoneyAmount 调用点（0x080B3016 钱包、0x080AF11A 结账、
; 0x080AF1AE 普通商品、0x080AF1E6 装饰品）：普通商品/装饰品调用点原本已为
; 中文「元」各左移过 1 列；统一 -1 后普通商品恢复原版 0x18，装饰品改为 0x18
; （见 shop_price_shift.asm），保持两步商品列位置不变。窗口边框/价格列文本
; 本身不动。确认框左上角金额首位被 12px 汉字第二列覆盖的根因在共享
; 渲染器 text_tile.c（跨两列只检查首列），改为按 ncols 整段检查占槽。
; =============================================================================

.org MoneyPrintLeft_01
    sub     r1, r5, #1

; 卖出数量窗的价格由 0x080A2990 直接调 Menu_PrintText(模板 0x083EA0E3,
; left=6, top=11)，不经 PrintMoneyAmount：0129BA movs r1,#6 → #5。
.org ShopSellPriceLeft_01
    mov     r1, #5
