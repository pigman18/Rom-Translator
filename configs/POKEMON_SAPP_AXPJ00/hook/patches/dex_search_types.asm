; =============================================================================
; [图鉴搜索] sDexSearchTypeOptions 属性筛选名称指针同步迁表（2026-12-20）
; -----------------------------------------------------------------------------
; 0x0838842C 起 18 项 {u32 prefix, u32 text}（首项「なし」 + 17 属性）。
; 原 17 个属性名指针直指旧属性名表 0x081CBA9C + type_idx*5（stride 5）；
; 16MB 迁表后属性名表在 0x08EC8000（stride 17），旧指针会继续显示日文。
; 保留「なし」项不改，仅把 17 个属性名指针改到 0x08EC8000 + idx*17。
; =============================================================================
.org DexSearchTypes_01
    .word 0x08EC8000    ; type  0 ノーマル -> 一般
.org DexSearchTypes_02
    .word 0x08EC8011    ; type  1 かくとう -> 格斗
.org DexSearchTypes_03
    .word 0x08EC8022    ; type  2 ひこう -> 飞行
.org DexSearchTypes_04
    .word 0x08EC8033    ; type  3 どく -> 毒
.org DexSearchTypes_05
    .word 0x08EC8044    ; type  4 じめん -> 地面
.org DexSearchTypes_06
    .word 0x08EC8055    ; type  5 いわ -> 岩石
.org DexSearchTypes_07
    .word 0x08EC8066    ; type  6 むし -> 虫
.org DexSearchTypes_08
    .word 0x08EC8077    ; type  7 ゴースト -> 幽灵
.org DexSearchTypes_09
    .word 0x08EC8088    ; type  8 はがね -> 钢
.org DexSearchTypes_10
    .word 0x08EC80AA    ; type 10 ほのお -> 火
.org DexSearchTypes_11
    .word 0x08EC80BB    ; type 11 みず -> 水
.org DexSearchTypes_12
    .word 0x08EC80CC    ; type 12 くさ -> 草
.org DexSearchTypes_13
    .word 0x08EC80DD    ; type 13 でんき -> 电
.org DexSearchTypes_14
    .word 0x08EC80EE    ; type 14 エスパー -> 超能力
.org DexSearchTypes_15
    .word 0x08EC80FF    ; type 15 こおり -> 冰
.org DexSearchTypes_16
    .word 0x08EC8110    ; type 16 ドラゴン -> 龙
.org DexSearchTypes_17
    .word 0x08EC8121    ; type 17 あく -> 恶
