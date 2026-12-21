; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档116: 三处 PC 列表 `Menu_PrintText` 调用点（`0x08135776/A8/C8`）改跳 `0x081B50D8` 跳板（Sapphire `0x081B5068`）→ `ItemStorage_PrintItemName_C`；跳板槽复用自 `0x0811C7AA` 的重复 NickSlot trampoline。
; ============================================================================
; pc_item_name_spacing.asm — PC 道具列表名称列 FC14 半角色距包装
; ----------------------------------------------------------------------------
; 列表三处 Menu_PrintText 调用点（JP 0x08135776 / 0x081357A8 / 0x081357C8）
; 原 r0=名称串 / r1=left / r2=row，改跳 0x081B50D8 跳板 → C 包装函数：
; 在名称串前后包 FC 14 06 / FC 14 00 后原样调用 Menu_PrintText。
; 跳板槽 0x081B50D8 原为 NickSlot2_Tramp（与 0x081B504C NickSlot_Tramp
; 目标相同）；0x0811C7AA 已改为直接 bl NickSlot_Tramp，槽位腾出。
; ============================================================================
.org PcItemNameSpacing_01
    bl ItemStorage_PrintItemName_Tramp
.org PcItemNameSpacing_02
    bl ItemStorage_PrintItemName_Tramp
.org PcItemNameSpacing_03
    bl ItemStorage_PrintItemName_Tramp

.org PcItemNameSpacing_04
ItemStorage_PrintItemName_Tramp:
    ldr r3, =(ItemStorage_PrintItemName_C | 1)
    bx r3
    .pool
