; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档127: `Pokedex_06`（`0x0808ACCA`）改跳 `PokedexDexNum_Tramp`（跳板放 tileset 尾部 8B：Ruby `0x0837CB2C` / Sapphire `0x0837CB24`）；`Pokedex_07`（`0x0808B72C`）滑块 `movs r1,#0xE4→#0xE8`。
; =============================================================================
; [P19~P23] 图鉴列表页名字列间距（纯值，5 处共用常量）
; pokeruby: src/pokedex.c 列表页 CreateMonName(0, col, row*2)
; 常量唯一来源: game_addrs.asm DEX_NAME_COLUMN（0x16，紧贴编号给长名留宽）
; =============================================================================

.org Pokedex_01
    mov r1, DEX_NAME_COLUMN

.org Pokedex_02
    mov r1, DEX_NAME_COLUMN

.org Pokedex_03
    mov r1, DEX_NAME_COLUMN

.org Pokedex_04
    mov r1, DEX_NAME_COLUMN

.org Pokedex_05
    mov r1, DEX_NAME_COLUMN

; =============================================================================
; [P24] （已删除，2026-12-11）
; -----------------------------------------------------------------------------
; 原补丁把 0x0808ADB2 的 `beq end` 改成 nop，让 CreateMonName 的拷贝循环
; 把源串的 FF 写进栈缓冲。但 [P27] 已用 PokedexName_hook.c 整函数接管
; 0x0808AD44（自己构造 40B 缓冲 + 显式 FF 终止符），该地址落在被替换的
; 旧函数体内，全 ROM 外部零跳转、零字面量引用（已静态验证），补丁本身
; 已无任何执行意义，删除以免误读为「仍在生效的修复」。
; =============================================================================

; =============================================================================
; [P44] 图鉴列表布局收窄到 +2px（2026-12-21，BG1 map + tileset 边框）
; -----------------------------------------------------------------------------
; 实测美版汉化面板内部 x134..237（右框 x238..239）；但名字列左移到像素
; x172 后无需再加宽 4px：+2px 版内部 x134..235、右框 x236..237、外侧灰
; x238..239，五字名墨迹 x172..230，右侧留白 5px（白框内 1px）。
;   - tileset 0x0A/0x0B 由 dex_bg_tiles_from_cn.py 重建为 2px 版（左角 0x09
;     沿用 CN；0x0A 轨 x0-1/框 x4-5/灰 x6-7；0x0B 右角右移 2px）；资产
;     dex_tabs_tiles.bin 2608B/原槽 2654B；
;   - 本文件写 BG1 map（Ruby 0x0837BA50 / Sapphire 0x0837BA48，332B/335B）：
;       (16,1)/(16,18) 左角 tile 0x0B→0x09；
;       (28,2..17) 旧滚动条轨 tile 0x09→0x00。
; 生成脚本：scripts/tiles/dex_list_panel_map.py
; =============================================================================
.org DexListPanelMap_01
    .incbin "./assets/dex_list_panel_map.bin"

; [P44b] 图鉴列表选中白框加宽 8px：BG3 map（Ruby 0x0837BBA0 / Sapphire 0x0837BB98）
; 右端盖 tile 0x6D 从 col27 移到 col28，col27 用白框内部 tile 0x02；
; 实测白框右缘 x222→x231，覆盖五字名 x172..230。
; 生成：scripts/tiles/dex_list_panel_map.py（188B/原槽 188B 原地）
.org DexListHighlight_01
    .incbin "./assets/dex_list_highlight_map.bin"

; [P44c] 滚动条黑色滑块对齐 2px 版下拉条：CreateInterfaceSprites
; 0x0808B72C movs r1,#0xE4(228) → #0xE8(232)；轨道 x232..233，滑块 x231..234。
.org Pokedex_07
    .dh 0x21E8

; =============================================================================
; [P45] 图鉴列表编号 PCS 步进缩短为 6px（2026-12-21）
; -----------------------------------------------------------------------------
; 实测美版汉化编号 3 位占约 16px（原生比例字宽 5~6px/位），我方 tm1 固定
; 8px/位占 24px。CreateMonDexNum 在 0x0808ACCA 调 Menu_PrintText(text, x+1, y)，
; 改跳本跳板 → PokedexDexNum_Print_C：在栈上包 FC 14 06 + 原 3 位数字 +
; FC 14 00 + FF 后调 Menu_PrintText。中文 F7 不变；tm1 的 FC14 由引擎
; grid_pcs_advance 支持，其他 tm1 窗口 spacing=0 仍 8px。实测编号墨迹
; x153–157/x159–163/x165–169；配合名字列 0x15 + FC17 04（x172）间隔 3px。
; 跳板槽：tileset 0x0837C0D4 新压缩流 2608B 后、下一资源 0x0837CB34 前的
; 空闲尾 8B（0x0837CB2C..33；Sapphire 0x0837CB24..2B）；须保持 tileset
; 压缩 ≤ 2648B（留 8B 给本跳板）。
; =============================================================================
.org Pokedex_06
    bl PokedexDexNum_Tramp

.org PokedexDexNum_Stub
PokedexDexNum_Tramp:
    ldr r3, =(PokedexDexNum_Print_C | 1)
    bx r3
    .pool
