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
; ============================================================================

.org 0x0804F210
    bl BerryBlender_MadeDst_Tramp

.org 0x0804F21C
    bl BerryBlender_PrintPtr_Tramp

; 跳板位置：原版 0x081B5049 起 355B 全 0 空洞内，当前产物实测空余的
; 0x081B50F8..50FF（8B）与 0x081B5128..512F（8B，summary 0x5130 之前）。
.org 0x081B50F8
BerryBlender_MadeDst_Tramp:
    ldr r3, =(BerryBlender_MadeDst_C | 1)
    bx r3
    .pool

.org 0x081B5128
BerryBlender_PrintPtr_Tramp:
    ldr r3, =(BerryBlender_PrintPtr_C | 1)
    bx r3
    .pool
