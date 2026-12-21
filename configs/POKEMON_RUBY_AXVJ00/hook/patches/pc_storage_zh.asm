; =============================================================================
; pc_storage_zh.asm — PC 盒子静态标签汉化（2026-12-13）
; -----------------------------------------------------------------------------
; 资产由 scripts/tiles/pc_storage_zh.py 生成：
;   pcbox_header_zh.lz   标题「ポケモンデータ」→「宝可梦概况」等 21 tile
;   pc_storage_ui_zh.lz  关闭盒子 / 返回 / 队伍宝可梦 共 40 tile
;
; 依据（实测）：
;   · header / misc 都是 lz77_swap；标准 LZ77 解压会错位，误判成动态文字。
;   · JP header（box_panel 重定位到 0x08EC5000）解压 1504B 与运行时
;     BG0 0x5000 的 47 tile 逐字节一致；misc 0x0838C320 解压 2720B 与
;     BG1 0x6800 的 85 tile 逐字节一致。
;   · CN 版同场景 tile 复制：标题 tile ID 相同；按钮按屏幕格位复制。
;
; 0x08EC5000 先由 box_panel.asm 写入原流，这里覆盖为含中文标题的新流；
; 新流 525B < 旧流 557B，LZ 头自带解压长度，尾部旧字节不会被解压。
; misc 新流 1030B < 原位槽 1130B，原地覆盖，不改加载指针。
; =============================================================================

.org PcStorageZh_01
.incbin "./assets/pcbox_header_zh.lz"

.org PcStorageZh_02
.incbin "./assets/pc_storage_ui_zh.lz"
