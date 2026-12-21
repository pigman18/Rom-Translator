; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档100: 初始宝可梦标签分类名按 `0xFF` 终止、上限 `0x1D` 字节（P43）；物种名 stride 24 / 基址 `0x089CA354`（P44）；第二行按像素向上取整（P45）；底框右界 `0x14`（96px，P46）。
; =============================================================================
; [P06 P09~P12] 初始宠选择 label（纯值/就地改写，无 C 依赖）
; pokeruby: src/starter_choose.c CreateStarterPokemonLabel() @0x081053A8
; =============================================================================

; --- [P06] label 擦除右边界：left+8 -> 固定 29 列 ---
; 日版按假名宽度擦 left+8 列，中文名(12px)更宽 -> 右半 tile 残留碎字。
; 屏上同时只显示一个 label，擦到窗口最右不误伤。
.org InitialPoke_01
    mov r2, 0x1D            ; 原 adds r2,#8

; --- [P09~P12] B06 第一行栈溢出 -> 宝可梦名重复打印 ---
; 栈帧 0x20->0x60 两行 buffer 隔离；「ポケモン」拷贝从固定 5B 改为拷到
; 0xFF（上限 0x11），F7 序列完整落盘，无悬空 F7、无溢出。
.org InitialPoke_02
    sub sp, 0x60            ; 原 sub sp,0x20

.org InitialPoke_03
    add sp, 0x60            ; 配对还原

; --- [P43] 分类名拷贝循环：按 0xFF 终止 + 长度放到 0x1D ---
; 日版分类名是按 0x00 结尾的 PCS 字符串、上限 5 字节（cmp r7,#4）。
; 译文分类名经 GetPokedexCategory 跳到中文 F7 表：F7 00 hi lo 内含 0x00，
; 且以 0xFF 结尾（最长 16B+FF）。旧循环拷完首个 F7 就遇 0x00 停止，
; 只剩一个悬空 F7 码；改为拷到 0xFF（上限 0x1D 字节，先 5B 颜色码，
; 第一行缓冲 0x30B 足够容纳 分类 + 宝可梦 13B）。
; 同时保留原初始化：sb = sp+0x30；sl = selection<<1。
.org InitialPoke_04
StarterCatCopyStart:
    ldrb r0, [r5]
    add r1, sp, #0x30       ; 第二行 buffer sp+0x10 -> sp+0x30
    .dh 0x4689              ; mov sb, r1
    lsl r6, r6, #1
    .dh 0x46B2              ; mov sl, r6
StarterCatCopyLoop:
    add r0, r5, r7
    ldrb r0, [r0]
    cmp r0, #0xFF
    beq StarterCatCopyDone
    mov r1, sp
    add r1, r1, r4
    strb r0, [r1]
    add r7, #1
    add r4, #1
    cmp r7, #0x1D
    bls StarterCatCopyLoop
StarterCatCopyDone:
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop

; --- [P44] 第二行种族名改读中文表（24B stride，0x089CA354）---
; 原版：species*6 + 0x081CA354（JP 种族名）。中文表 0x089CA354 每字 F7 4B，
; 槽宽 24B；偏移计算两处 lsls #1 -> #3，基址字面量换中文表。
.org InitialPoke_05
    .dh 0x00C0              ; lsls r0,r0,#3（原 lsls r0,r0,#1）
.org InitialPoke_06
    .dh 0x00C9              ; lsls r1,r1,#3（原 lsls r1,r1,#1）
.org InitialPoke_07
    .dh 0x2F1D              ; cmp r7,#0x1D（原 cmp r7,#9）
.org InitialPoke_08
    .word 0x089CA354        ; gSpeciesNames -> 中文表

; --- [P45] 第二行右对齐按中文 12px 宽计算 ---
; 原版 r1 = left+9 - name字节数（每字 1B/8px）。中文 1 字 4B/12px，
; 按 tile 宽度取 ceil(r7*3/8)：r1 = left+9 - ((r7*3+7)>>3)。
.org InitialPoke_09
    add r0, r7, r7
    add r0, r0, r7
    add r0, #7
    lsr r0, r0, #3
    sub r1, r4, r0
    add r2, r6, #2

; --- [P46] label 深色底框加宽（右界 +4 -> +0x14，宽 80px -> 96px）---
; 日版 10 格底框（80px）按 8px 假名设计；中文分类最长为 7 字=84px
; （森林蜥蜴宝可梦），会超出底框压在亮草地上。右侧多留 16px 可容纳。
; 0x081054FE 原 adds r4,#4（r4=(left+9)*8+4 的右边界常数）。
.org InitialPoke_10
    add r4, #0x14

; 0x0810544C 拷贝循环重写（原固定 5B：cmp r7,#4/bls），总字节数不变(0x1A)
.org InitialPoke_11
StarterPokeCopyLoop:
    mov r0, sp
    add r1, r0, r4
    add r0, r7, r2
    ldrb r0, [r0, #0]
    strb r0, [r1, #0]
    cmp r0, #0xFF
    beq StarterPokeCopyDone
    add r7, #1
    add r4, #1
    cmp r7, #0x11
    bls StarterPokeCopyLoop
    nop
    nop
StarterPokeCopyDone:
