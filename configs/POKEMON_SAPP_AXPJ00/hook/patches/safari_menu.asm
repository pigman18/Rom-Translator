; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档12（同步Ruby 129）: `0x08042B14` / `0x08042C44` 入口改跳 `SafariInfo_Line1_Draw_C|1` / `SafariInfo_Line2_Draw_C|1`；不修改 `0x0812699E` 的 Safari 选项 left（保持 `0x13`），保留 `BattleCursorClear/Draw` C trampoline。
; =============================================================================
; [P46] Safari 四格菜单中文字形布局适配（2026-12-21 修正）
; -----------------------------------------------------------------------------
; 根因（GDB 写监视实测）：旧补丁 left 19→18 后正文从列 18 起笔，光标被硬编码到
; 列 17（左边框）/ 28 / 26 并水平翻转；列 17 写入 0x0001/0x0002 覆盖边框 tile
; 0x1015，右列光标又随译文错位 4px。
; 修法：不再修改 0x0812699E（保持原版 left=19）；译文按美版汉化改为
; 「扔球  宝可块\n靠近  逃走」（两行右列 x=192 对齐）；0x0802B828 / 0x0802B7F0
; 改跳 C，仅 Safari 战斗把四格光标放到正文前列 18 / 23，统一 ▶ 箭头。
; =============================================================================
.org BattleCursorClear
    ldr r3, =(SafariMenu_CursorClear_C | 1)
    bx r3
    .pool

.org BattleCursorDraw
    ldr r3, =(SafariMenu_CursorDraw_C | 1)
    bx r3
    .pool

; Safari 战斗信息框两个绘制函数整体替换为 C（按第三方参考布局写 OAM tiles）
.org SafariInfo_Line1Entry
    ldr r3, =(SafariInfo_Line1_Draw_C | 1)
    bx r3
    .pool

.org SafariInfo_Line2Entry
    ldr r3, =(SafariInfo_Line2_Draw_C | 1)
    bx r3
    .pool
