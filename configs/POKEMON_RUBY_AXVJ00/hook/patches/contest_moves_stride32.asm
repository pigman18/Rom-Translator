; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档105: 仅把 3 处共享 move×32 缩放的 gContestMoves 基址字面量 `0x0809CAF4/0x0809CBE4/0x080A78D0` 改为 `0x08900000` 镜像表；原表 `0x083A4A44` 与其余 stride-8 访问保持原样。
; ============================================================================
; [摘要页 华丽大赛技能] gContestMoves 共享索引修复（2026-12-18）
; ----------------------------------------------------------------------------
; 背景：gMoveNames 0x081CACFC（355×8B）经流水线扩为 stride 32 @0x08E70AF4。
; 摘要华丽大赛技能页 3 处代码把同一个 move*8 索引寄存器同时用于 gMoveNames
; 和 gContestMoves（0x083A4A44，355×8B）：
;   0x0809CA1C -> 0x0809CAB8（category）
;   0x0809CB28/40 -> 0x0809CBC0（category）
;   0x080A7818 -> 0x080A7832（effect）
; 流水线把该移位改为 ×32 后，gContestMoves 也按 32 步长读取 → 越界随机字节
; → 类别图标错乱（部分显示成花图块/别的类别），按 A 切换时崩溃（invalid jump）。
;
; 修法：生成 gContestMoves 的 stride-32 镜像表放在 0x08900000（原版 355 项
;       原 8B + 24B 0 填充；scripts/tables/emit_contest_moves_stride32.py），
;       仅把这 3 处基址字面量改指镜像表；其他按 stride 8 访问的代码仍读原表。
; ============================================================================

.org ContestMovesStride32_01
    .word 0x08900000
.org ContestMovesStride32_02
    .word 0x08900000
.org ContestMovesStride32_03
    .word 0x08900000

.org ContestMovesStride32_04
    .incbin "./assets/contest_moves_stride32.bin"
