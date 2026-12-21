; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档123: 命名键盘按钮 4 个 OAM sprite 已迁 `configs/<game>/tiles/naming_*.0.png` + `tiles/meta/`，本补丁不再 `.incbin`。
; =============================================================================
; [命名键盘按钮] 0x083A2618(もどる→回退) / 0x083A2818(おわる→確定) 40x24 raw tile
; 迁移（2026-12-21）：改走常规 tiles 管线，PNG/meta 在
;   configs/<game>/tiles/naming_btn_{back,ok}.0.png + tiles/meta/0x083A2618|0x083A2818_meta.json
;   （indexed_png=true 保留 idx12/idx14 同色不同索引，rt full 的 tiles 阶段原地导入）。
; 本文件不再 .incbin 图形数据；选中脉冲仍由原 palette 动画（idx14）负责。
; =============================================================================
