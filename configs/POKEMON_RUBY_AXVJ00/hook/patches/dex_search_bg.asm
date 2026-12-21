; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档115: `.incbin dex_search_tiles.lz77` 到 `0x08EC7000` 并把 `0x0808E664` 字面量改为该地址；Sapphire 同偏移经 `rs_hook_port.py` 共用。
; =============================================================================
; [图鉴搜索界面] BG3 静态标签图块集替换为 CN 参考中文图（2026-12-20）
; -----------------------------------------------------------------------------
; 绘制路径实测（render_layers.py / 帧 search_type_sel）：
;   DISPCNT=0x1C40 → BG2(0x08000/0x07000) 动态文字 + BG3(0x00000/0x07800)
;   静态菜单（红/绿胶囊标签与白框），OAM 0 个 ⇒ 属 BG tile，不是 sprite。
; JP Task_LoadSearchMenu（0x0808E5F0 起）：
;   0x0808E664 字面量 = 0x08387B14（gPokedexMenuSearch_Gfx，lz77_swap，
;   解压 0x1000 = 128 个 4bpp tile）→ 0x06000000（BG3 char base 0）；
;   0x0808E668 = 0x083880A0（tilemap，0x500，tile 号布局 CN/JP 一致，不改）；
;   0x0808E670 = 0x08387A96（palette，bank0..5 与 CN 逐字节一致，不改）。
; CN 参考 ROM（宝可梦红宝石美版汉化.gba）中文 tileset lz77_swap 流 1573B；
; JP 原槽 1417B 放不下 → 放 16MB 布局空闲间隙 0x08EC7000..0x08EC8000，
; 改 0x0808E664 字面量指向新址。生成脚本：scripts/tiles/dex_search_bg_from_cn.py
; =============================================================================
.org DexSearchBg_01
DexSearchTiles:
    .incbin "./assets/dex_search_tiles.lz77"

.org DexSearchBg_02
    .word DexSearchTiles
