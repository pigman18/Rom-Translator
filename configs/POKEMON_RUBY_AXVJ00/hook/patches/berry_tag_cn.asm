; ============================================================================
; berry_tag_cn.asm — 树果标签页（きのみのタグ）静态资产汉化 + 短名 + 五味道红圈位置
; ----------------------------------------------------------------------------
; 1) 静态 BG 资产（CN 参考 ROM 对照，lz77_swap）：
;    JP 初始化函数 0x08140FD0 状态 0/1/2 分别加载：
;      0x08141014 ldr r0, =0x087F34F4 (gBerryCheck_Gfx)     → 改 0x08EC4000
;      0x08141024 ldr r0, =0x087F39B8 (berry_tag BG1 map)    → 改 0x08EC4400
;      0x08141044 ldr r0, =0x087F3B4C (berry_tag_title BG2)  → 改 0x08EC4600
;    CN 参考 ROM（SHA 84952cc9…）对应资产解压后：gfx 0xC00（含中文
;    辣/涩/甜/苦/酸），BG1 0x800，BG2 0x800（标题「树果标签」），palette 与
;    JP 逐字节相同；由 scripts/tiles/berry_tag_from_cn.py 生成三份 .lz。
;    数据分别放在 0x08EC4000..43D7（gfx）/ 0x08EC4400..459C（bg1）/
;    0x08EC4600..472C（bg2）；位于 contest header 数据 0x08EC1000..0x08EC33A0 之后
;    的空闲区。tiles 阶段按构建后 ROM 末尾 0x08F00000 起
;    继续分配重定位数据（流水线日志 new_palette=0x08F00000），最终对齐 16MB。
;
; 2) 树果标签短名（43 只）：0x0814122E 原 bl Menu_PrintText(berryInfo->name,
;    left=15, top=4) 改跳 0x081B50D0 跳板（原 8B 全 0 空洞，0x50D8 起已有
;    其它跳板）→ BerryTag_PrintName_C：按 gSpecialVar_ItemId(0x0203825C) 取
;    已翻译道具名再打印。详见 src/berry/BerryTag_PrintName_hook.c。
;
; 3) 树果标签五味道红圈位置（CN 参考）：
;    JP 0x081412F8 调 sprite 创建（0x080A3900）的 x 常量
;    0x0814132C/40/54/68/7C = 60/92/124/156/188（32px 步进，配日文多字）；
;    CN ROM 同函数为 48/88/128/168/208（40px 步进，配单字 辣/涩/甜/苦/酸）。
;    只换 BG 资产会留下 JP 红圈位置 → 错位；此处改成 CN 五值。
; ============================================================================

; --- 1) 静态资产指针 ---
.org BerryTagCn_01
    .word 0x08EC4000
.org BerryTagCn_02
    .word 0x08EC4400
.org BerryTagCn_03
    .word 0x08EC4600

.org BerryTagCn_04
    .incbin "./assets/berry_tag_cn_gfx.lz"
.org BerryTagCn_05
    .incbin "./assets/berry_tag_cn_bg1.lz"
.org BerryTagCn_06
    .incbin "./assets/berry_tag_cn_bg2.lz"

; --- 2) 树果短名打印跳板 ---
.org BerryTagCn_07
    bl 0x081B50D0
.org BerryTagCn_08
BerryTag_PrintName_Tramp:
    ldr r3, =(BerryTag_PrintName_C | 1)
    bx r3
    .pool

; --- 3) 树果标签五味道红圈 x 坐标（JP→CN） ---
.org BerryTagCn_09
    .dh 0x2030              ; 60 → 48  （辣）
.org BerryTagCn_10
    .dh 0x2058              ; 92 → 88  （涩）
.org BerryTagCn_11
    .dh 0x2080              ; 124 → 128（甜）
.org BerryTagCn_12
    .dh 0x20A8              ; 156 → 168（苦）
.org BerryTagCn_13
    .dh 0x20D0              ; 188 → 208（酸）
