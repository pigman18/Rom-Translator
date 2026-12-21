; ============================================================================
; berry_blender_cn.asm — 树果搅拌机完成提示文本缓冲溢出修复（游戏侧）
; ----------------------------------------------------------------------------
; 根因：gBerryBlenderData 的内联 stringVar 缓冲只有 51B
;   （0x020180A1..0x020180D3），后面紧接 gameFrameTime/framesToWait/
;   field_142(缩放)/field_144,146(BG 卷动)/scores/playerPlaces/
;   BgAffineDstData(0x02018110) 等运行字段。日文 1B/字放得下；汉化 F7 文本
;   4B/字，Blender_PrintMadePokeblockString 生成的完成提示 81B+FF 写出缓冲，
;   覆盖缩放/卷动字段 → 每帧 BG 仿射/卷动被污染源值驱动，完成后全屏乱飘。
;
; 修法：在 0x0804F210 的调用点改调 BerryBlender_MadeDst_C，让
;   Blender_PrintMadePokeblockString 写入外部 192B 安全缓冲 0x0203FD40；
;   0x0804F21C 原“取 stringVar 再打印”的两条指令改调
;   BerryBlender_PrintPtr_C 返回同一缓冲指针。详见
;   src/berry/BerryBlender_TextBuf_hook.c。
;
; 另：对手名函数 0x0804BA90 原代码用单基址 0x081EC166 加偏移 +6/+0xC 取
;   おとこのこ/おんなのこ；流水线只重定位基址「おじさん→叔叔」到新区，
;   偏移落在 F7 串字节内 → 伙伴名乱码/空白。入口改为跳
;   BerryBlender_PlayerNames_C（独立中文对手名 + 原计数/玩家名逻辑）。
;   详见 src/berry/BerryBlender_PlayerNames_hook.c。
; ============================================================================

.org BerryBlenderCn_01
    ldr r3, =(BerryBlender_PlayerNames_C | 1)
    bx r3
    .pool

.org BerryBlenderCn_02
    bl BerryBlender_MadeDst_Tramp

.org BerryBlenderCn_03
    bl BerryBlender_PrintPtr_Tramp

; 跳板位置：原版 0x081B4FD9 起 355B 全 0 空洞内，当前产物实测空余的
; 0x081B5088..50FF（8B）与 0x081B50B8..512F（8B，summary 0x5130 之前）。
.org BerryBlenderCn_04
BerryBlender_MadeDst_Tramp:
    ldr r3, =(BerryBlender_MadeDst_C | 1)
    bx r3
    .pool

.org BerryBlenderCn_05
BerryBlender_PrintPtr_Tramp:
    ldr r3, =(BerryBlender_PrintPtr_C | 1)
    bx r3
    .pool

; 结果页树果名（0x0804F01C 原 bl StringCopy + 0x0804F020..F02C 后缀拼接）：
; C 函数在 game.bin（0x0880xxxx）超出 Thumb BL ±4MB，故在函数内用 16B 局部桩：
;   F01C bl F024       → F024 桩；lr=F020
;   F020 b F02C        → C 返回后跳过 gOtherText_Berry 后缀拼接
;   F022 nop
;   F024 ldr r3,[pc,#0] → F028 .word BerryBlender_ResultName_C | 1
;   F026 bx r3
;   F028 .word BerryBlender_ResultName_C | 1
; C 参数沿用原 StringCopy 调用前的 r0=stringVar、r1=blendedBerries[place].name。
.org BerryBlenderCn_06
    bl 0x0804F024
    b 0x0804F02C
    nop
    ldr r3, [pc, #0]
    bx r3
    .word BerryBlender_ResultName_C | 1
