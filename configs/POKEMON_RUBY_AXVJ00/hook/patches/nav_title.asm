; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档101: 模板 `0x081BB7B4` backgroundColor `0x0F→0x00`（tm1 背景色取 `tpl[6]`），消除训练家之眼左栏粉色方块。
; 文档102: 8B 桩把 `0x080EC2E0` 指向 `PokeNav_LeftLocName_Hook` C 实现，原 InitWindow/Menu_PrintText 调用链保持不变。
; =============================================================================
; [顶部导航器] POKéMON NAVIGATOR 条带（BG1）→ 宝可梦 导航器
; -----------------------------------------------------------------------------
; 对照 CN 汉化版：CN 在 0x080EEEB0 处把 tileset/map 指针改为其重定位数据。
; 日版同位置代码：
;   0x080EA0D4 ldr r0,=0x083B4BD0 (tileset) → VRAM 0x0600C000
;   0x080EA0E8 ldr r0,=0x083B5148 (map)     → VRAM 0x0600D800
; 本 patch 把 CN 的两块 LZ77(swap) 数据原样放到 ROM 空闲区，并改这两个指针。
; 调色板实测与日版 BG bank1 逐字节相同，无需改。
; =============================================================================
.org NavTitle_01
NavTitleTiles:
    .incbin "./assets/nav_title_tiles.bin"

.org NavTitle_02
NavTitleMap:
    .incbin "./assets/nav_title_map.bin"

.org NavTitle_03
    .word NavTitleTiles

.org NavTitle_04
    .word NavTitleMap

; --- [左栏窗模板] 0x081BB7B4 backgroundColor（模板 +6）0x0F -> 0x00 ---
; 原版左栏（地点/注册人数/对战次数/数字）字模底色实测索引 0；模板字段是 0x0F，
; 中文 grid tm1 按 tpl[6] 着色会画成调色板 15 的粉色底块。
.org NavTitle_05
    .byte 0x00

; --- [左栏地点名] 0x080EC2E0 → C hook：按像素宽度右对齐并覆盖旧列 ---
.org NavTitle_06
    ldr r3, =(PokeNav_LeftLocName_Hook | 1)
    bx r3
.pool
