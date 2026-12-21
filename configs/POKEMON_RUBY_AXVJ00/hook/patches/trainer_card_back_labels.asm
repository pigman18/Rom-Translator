; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档118: 六个背面标签函数栈缓冲/拷贝长度统一改为 `0x60`（`sub sp,#0x60`/`movs r2,#0x60`/`add sp,#0x60`）；宝可方块值列 `left 0x13→0x17`；保留「回 / 人」静态后缀不改。
; 训练家卡片背面六条标签：中文 4B F7 编码防固定长度拷贝截断
;
; 背景（2026-12-20 实测）：
;   0x08090B58 HOF、0x08090C14 连线、0x08090CA0 对战塔、0x08090D2C 华丽大赛、
;   0x08090D94 宝可方块、0x08090DF4 交换 六个标签函数各自把日文原文用
;   memcpy(sp, ptr, 固定长度) 拷进 16~24B 栈缓冲：13/20/20/17/23/11 字节
;   （正好是日文 1B 编码 + FF 的长度）。中文 F7 token 每字 4B，超过固定长度
;   就会被截断成乱码（GDB 实测栈缓冲只剩前 3 个 F7 token）。
;
; 修法：
;   六个函数栈缓冲统一扩到 0x60，拷贝长度改 0x60；Menu_PrintText 读到 FF 即止。
;   日版值列、值后的「回 / 人」BG1 后缀 tile 保持原样（不 NOP）；
;   仅把宝可方块值列 left 0x13 -> 0x17（右对齐到 x=224），避免它与
;   「（与朋友）制作的宝可方块数」长标签的「块/数」重叠。
;
; Ruby/Sapphire 该段代码地址相同（rs_addr_map 实测 delta=0），补丁两边共用。

; --- HOF 标签 0x08090B58：栈 0x10 -> 0x60，拷贝 13 -> 0x60 ---
.org TrainerCardBackLabels_01
    .hword 0xB098               ; sub sp, #0x60
.org TrainerCardBackLabels_02
    .hword 0x2260               ; movs r2, #0x60
.org TrainerCardBackLabels_03
    .hword 0xB018               ; add sp, #0x60

; --- 连线对战标签 0x08090C14：栈 0x14 -> 0x60，拷贝 0x14 -> 0x60 ---
.org TrainerCardBackLabels_04
    .hword 0xB098
.org TrainerCardBackLabels_05
    .hword 0x2260
.org TrainerCardBackLabels_06
    .hword 0xB018

; --- 对战塔标签 0x08090CA0：栈 0x14 -> 0x60，拷贝 0x14 -> 0x60 ---
.org TrainerCardBackLabels_07
    .hword 0xB098
.org TrainerCardBackLabels_08
    .hword 0x2260
.org TrainerCardBackLabels_09
    .hword 0xB018

; --- 华丽大赛标签 0x08090D2C：栈 0x14 -> 0x60，拷贝 0x11 -> 0x60 ---
.org TrainerCardBackLabels_10
    .hword 0xB098
.org TrainerCardBackLabels_11
    .hword 0x2260
.org TrainerCardBackLabels_12
    .hword 0xB018

; --- 宝可方块标签 0x08090D94：栈 0x18 -> 0x60，拷贝 0x17 -> 0x60 ---
.org TrainerCardBackLabels_13
    .hword 0xB098
.org TrainerCardBackLabels_14
    .hword 0x2260
.org TrainerCardBackLabels_15
    .hword 0xB018

; 宝可方块值列 left 19 -> 23（结束于 x=224，避开长标签）
.org TrainerCardBackLabels_16
    .hword 0x2117               ; movs r1, #0x17

; --- 交换标签 0x08090DF4：栈 0x0C -> 0x60，拷贝 0x0B -> 0x60 ---
.org TrainerCardBackLabels_17
    .hword 0xB098
.org TrainerCardBackLabels_18
    .hword 0x2260
.org TrainerCardBackLabels_19
    .hword 0xB018
