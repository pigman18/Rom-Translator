; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档119: `0x080B0790` 入口尾调 `GetStringWidthColumns|1`；Ruby/Sapphire 该地址 delta=0，所有 multichoice/drawboxtext/PC menu 调用者共用正确列数。
; 菜单宽度测量 0x080B0790：原版逐字节计数会把 4B F7 汉字算成 4 列（32px），
; 选美「听说明」等长选项菜单窗口越界/异常变宽；改跳 C 实现 GetStringWidthColumns
; （F7 12px / PCS 8px / 控制码跳过 / ceil 到 8px 列）。Ruby/Sapphire 地址 delta=0。
.org MultichoiceWidth_01
    ldr r3, =(GetStringWidthColumns | 1)
    bx r3
    .pool
