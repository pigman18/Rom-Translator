; [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
; 文档109: 已证伪地址（勿再引用）：`GetGlyphWidth` `0x08004228`、`GetExtCtrlCodeLength` `0x080042AC`、`GetStringWidth` `0x0800450C`、`Text_GetStringWidthFromWindowTemplate` `0x08003770`；已验证符号以此处与 `20-渲染与钩子.md` 为准。
; AXVJ (Pocket Monsters Ruby JP) — master address & constant file
; ROM SHA1: 5C5E546720300B99AE45D2AA35C646C8B8FF5C56
; Single source of truth for hook addresses. Referenced by:
;   - main.asm / src/*.s  (equ, via .include "./game_addrs.asm")
;   - game.h ADDR_*       (via scripts/font/gen_game_h_from_addrs.py, `; C:` markers)
; 2026-08 purged: only equ actually referenced by hook (asm .org/call or
; C game.h ADDR_*). Removed addresses → symbols/pokeruby_jp.sym UNVERIFIED.

; --- Core text printer ---
; PrintNextChar ≈ pret/pokeruby PrintNextChar (src/text.c)；P01 订其入口整函数替换
PrintNextChar                          equ 0x080032F8
CallViaR2                              equ 0x081B12DC  ; C: ADDR_CALL_VIA_R2
FontFuncTable                          equ 0x081BB3AC  ; C: ADDR_FONT_FUNC_TABLE

; --- Glyph draw / blit (C layer via ADDR_* in src/game.h) ---
CopyGlyph1bppTo4bpp                    equ 0x08003830  ; C: ADDR_COPY_GLYPH_1BPP_4BPP
CopyGlyph2bppTo4bpp                    equ 0x080038A0  ; C: ADDR_COPY_GLYPH_2BPP_4BPP
GetGlyphTilePointers                   equ 0x08003730  ; C: ADDR_GET_GLYPH_TILE_PTRS
UpdateTilemap                          equ 0x080036DC  ; C: ADDR_UPDATE_TILEMAP
; 原生 tm1 等宽打印（FontFuncTable[1] @0x081BB3AC[1]）：FontSubTable[fontNum]
; 写预渲染字体 tile 表项 + [win+0x1B](cursorTileX)+=1。PCS 字形分发专用。
PrintGlyph_TextMode1_Origin            equ 0x0800360C  ; C: ADDR_PRINT_GLYPH_TM1_ORIGIN
; 分区器（多帧字库加载 worker，(tpl, startOffset, glyphIdx)——gdb 采集 2656 命中
; 实证 JP 与美版同址；窗体初始化=旧文本作废=CHS 页游标复位点）。
InitWindowTileData                     equ 0x08002A50  ; C: ADDR_INIT_WINDOW_TILE_DATA
; FA/FB → DrawInitialDownArrow：画等 A 的 ▼（再进 state 8/9）
DrawInitialDownArrow                   equ 0x08003F4C  ; C: ADDR_DRAW_INITIAL_DOWN_ARROW
; P05 桩已折入 text.c static DrawInitialDownArrow（2026-08-24，入口不再订址）：
; 相位同步后尾跳原版主体延续点（原跳板 ldr r3,=0x08003DAD 同源；equ 取偶址）。
DrawInitialDownArrow_Body              equ 0x08003DAC  ; C: ADDR_DRAW_INITIAL_DOWN_ARROW_BODY

; --- text_jp2chs.c 全面接管所需的其余原生态（2026-08-23 反汇编定案） ---
Text_ClearWindow                       equ 0x08003BA8  ; C: ADDR_TEXT_CLEAR_WINDOW
PlayBGM                                equ 0x080724AC  ; C: ADDR_PLAY_BGM
PlaySE                                 equ 0x080724CC  ; C: ADDR_PLAY_SE

; --- String util ---
StringLength                           equ 0x0800436C  ; C: ADDR_STRING_LENGTH
; GetGlyphWidth/GetStringWidth：AXVJ 无原生函数，勿再订址（2026-08-22 反汇编定论）
; - 0x08004228 实为 {u32,u32} 表查映射（表@0x081BB8D4，6 callers），非宽度；
; - 0x08004530 实为 FA~FF 控制码字符串展开复制（125 callers），非宽度；
; - 日版打印步进由 FontFuncTable 各处理器硬编码（FontFunc[0]@0x08003568 画后 [win+0x18]+=2）；
; - 全 ROM 无 FC 控制码 switch 比较链、无 cmp#0x16 的 GetExtCtrlCodeLength 特征；
; - 美版才有（US=0x080048E8/0x08004BCC，pokeRS 挂 +2/+0x100）；中文宽度由 PrintNextChar_C 自管。

; --- 图鉴分类名行（UnusedPrintMonName，参数 name/left/top）---
UnusedPrintMonName                     equ 0x0808DD60
; 图鉴身高/体重数字（UnusedPrintDecimalNum，参数 value/left/top）
UnusedPrintDecimalNum                  equ 0x0808DDD4
; 能力页训练家备忘整段（AXVJ PokemonSummaryScreen_PrintTrainerMemo）
SummaryScreen_PrintTrainerMemo         equ 0x0809D03C  ; C: ADDR_SUMMARY_PRINT_TRAINER_MEMO
; 能力页物种名旁性别：原 bl StringLength @ 0x0809D256（D274 名表字面量勿动）
SummaryScreen_NameLayoutTiles          equ 0x0809D256
SummaryScreen_NameLayoutTiles_Epilogue equ 0x0809D26E
SummaryScreen_PrintGender              equ 0x0809D278
; 图鉴「???」占位串（AC*5 + 后缀 + FA FF）
DexTextUnknownPoke                     equ 0x083E9688  ; C: ADDR_DEX_TEXT_UNKNOWN_POKE

; --- Menu (shop/bag InitMenu ▶) ---
Menu_PrintText                         equ 0x0806F16C  ; C: ADDR_MENU_PRINT_TEXT
Menu_BlankWindowRect                   equ 0x0806F1D8  ; C: ADDR_MENU_BLANK_WINDOW_RECT
DrawOptionMenuChoice                   equ 0x080889F0  ; 设置窗口选项绘制（dst[2]=style）

; --- 领航员主菜单 tip（JP @0x080EA6C8；美版 sub_80EF428 不同：日版无 Align/CLEAR）---
; 表：kind0=083B8F24 / kind1=083B8F40 / kind2=083B8F4C；Print(str,4,17)
PokeNav_PrintMenuTip                   equ 0x080EA6C8
PokeNav_TipTable0                      equ 0x083B8F24  ; C: ADDR_POKENAV_TIP_TABLE0
PokeNav_TipTable1                      equ 0x083B8F40  ; C: ADDR_POKENAV_TIP_TABLE1
PokeNav_TipTable2                      equ 0x083B8F4C  ; C: ADDR_POKENAV_TIP_TABLE2
; 训练家之眼列表行拼接（space + class pad10 + name）；空槽填 0x11 空格
; 左侧 bg：grid_bg 认 tpl@0x081BB7B4；左栏打印 Init(0x25)（EC2E0/EBA1C）
PokeNav_TrainerEye_FormatListLine      equ 0x080F228C
PokeNav_TrainerEye_DetailEnter         equ 0x080EBF9C  ; 进详情拆说明指针
PokeNav_TrainerEye_PrintTitle          equ 0x080EF558  ; 红条标题 DMA
PokeNav_TrainerEye_PrintTitleSprite    equ 0x080EF43C  ; 红条标题精灵（详情）
PokeNav_TrainerEye_SkipListRow         equ 0x080EC364  ; 进详情时列表行重画（仅一处调用）
PokeNav_TrainerEye_ListRedraw          equ 0x080EBD2C  ; 列表重画；NEED_BLANK 时左栏重印
PokeNav_TrainerEye_DetailCase4Left     equ 0x080F2402  ; case4 里 bl 左栏 EC2E0 → nop
PokeNav_TrainerEye_PrintLocation       equ 0x080EB9C0  ; 左栏地点 ; C: ADDR_TE_PRINT_LOCATION
PokeNav_TrainerEye_PrintLeftLabels     equ 0x080EBA40  ; 左栏标签 r0=mode ; C: ADDR_TE_PRINT_LEFT_LABELS
PokeNav_TrainerEye_PrintLeftStats      equ 0x080EC2E0  ; 左栏统计 r0=sel ; C: ADDR_TE_PRINT_LEFT_STATS
PokeNav_BlkPtr                         equ 0x083B4BAC  ; C: ADDR_POKENAV_BLK_PTR
StringFill                             equ 0x080046F8  ; C: ADDR_STRING_FILL

; --- 领航员「状态 → 查找」列表/详情名字（2026-12-08）---
; 名字构造 sub_80F6514（pokeruby US 0x080F6514 → JP 0x080EF614）。
; 0x080EF696 原版两条移位：species 取到 r0 后转 r6；hook 重放后接入中文名。
; 0x080EB488 详情第二行 bl Menu_PrintText(unk88E9[index],13,3)。
; 两个跳板复用 0x081B50A0 / 0x081B5054 的 8B 空洞。
PokeNav_SearchName                     equ 0x080EF696
PokeNav_SearchName_Stub                equ 0x081B50A0
PokeNav_SearchDetailLine               equ 0x080EB488
PokeNav_SearchDetailLine_Stub          equ 0x081B5054
; 详情第一行 bl Menu_PrintText(unk882D[index],13,1)；跳板 0x081B50C0 为 8B 全零空洞。
PokeNav_SearchDetailName               equ 0x080EB442
PokeNav_SearchDetailName_Stub          equ 0x081B50C0
; 列表行打印 0x080EBCB4 内、Menu_PrintText 之前（adds r0,r5 / movs r1,#13）
PokeNav_SearchListRowText              equ 0x080EBCEE
PokeNav_SearchListRowText_Stub         equ 0x081B50B0

; --- 背包列表（地址备查；P37/P38 已撤，改 PrintNextChar 网格，见 BAG_LIST_TILE_COLLISION.md）---
Bag_RedrawPocket                      equ 0x080A0BF4  ; 口袋总绘跳转 items/key/TM/berry
Bag_PrintTMName                       equ 0x080A0770  ; TM/浆果名 Print helper（r2=left）

; --- 图鉴列表页名字列（唯一来源，C 里 DEX_NAME_COLUMN 同步此值）---
; 原版 0x17。汉化用 0x16：名字左移一格，给四/五字名（森林蜥蜴 / 代欧奇希斯）
; 多 8px，避免顶破列表右缘。编号末位与名首相邻；抢 tile 由 grid_tile_resolved 防。
DEX_NAME_COLUMN                        equ 0x15  ; C: ADDR_DEX_NAME_COLUMN

; --- 金额文字统一左移（PrintMoneyAmount 根因，2026-12-23）---
; 0x080B2FDC 原版 `adds r1, r5, #0`（Menu_PrintText 的 left = x），
; 改 `sub r1, r5, #1`：钱包(UpdateMoneyWindow)/结账价格/商品价格所有
; PrintMoneyAmount 调用统一左移 1 列，补偿中文 12px「元」比原版 8px「円」多 4px。



; --- Width / map-name popup ---
; 宽度函数定论见上方 String util 节注释（0x4B1C/0x4CC0 亦为 proximity 错猜）。
; 日版 DrawMapNamePopup：StringLength 后仍 GetMapName(fill=10) 填 0x00；
; 钩 StringLength 位点并跳过 pad+二次 GetMapName → MenuPrint。
DrawMapNamePopup                       equ 0x0809F654
DrawMapNamePopup_StringLength          equ 0x0809F67E
; --- 扩展区 / game.bin 装入点 ---
GameBinAddresses                       equ 0x08800000  ; C: ADDR_GAME_BIN
; StyleLeft 表已移除（宝可梦名起笔左移 = hook 常量 CHS_NAME_PHRASE_LEFT）
; PhraseOffsets / PhraseTable 已废弃（2026-11-12）：短语表不再生成，
; 0x08810000 / 0x08820000 两段归还为空闲。不要再用这两个地址。
FontChsNormal                          equ 0x08A00000  ; C: ADDR_FONT_CHS_NORMAL
; 8px 小汉库（meowth 管线生成，与 Normal 同 128B/字 容器；队伍名等小字窗使用）
FontChsSmall                           equ 0x08AE0000  ; C: ADDR_FONT_CHS_SMALL
; 中汉库（9x11 墨迹，2026-11-02 新增第 4 槽；源 middle.bdf）
; 落点 0x08BD0000 位于 8~16MB 扩展区（16MB 目标布局），且与 Sym/SlotTable/tiles 均不重叠。
FontChsMiddle                          equ 0x08BD0000  ; C: ADDR_FONT_CHS_MIDDLE
; 0x09500000 段：串页方案（2026-11-11 白天）曾在此后置烙入 4.4MB 页表，
; 该方案因「页池盖住原版场景图块」已整体退役，新引擎是纯函数 tile 网格，
; 构建期零页表。此常量只作历史地址登记，main.asm 不 include、C 不引用。
PageTableVMA                           equ 0x09500000
; FontFunc[1] 二级分发表 / font1/4 配对表（文档参考）
FontSubTable                           equ 0x081BB3BC  ; C: ADDR_FONT_SUBTABLE
FontType1Map                           equ 0x081B34A8  ; C: ADDR_FONT_TYPE1_MAP
; 0x09EA0000 归还为空闲。不要在 hook 里重新引入查表。
; EWRAM pitch slots (JP+CN share CHS pool; do not dual-path FontFunc):
;   ChsPitchCtrl  @ 0x0203FF80 (16B): cur, gen, pad[2], age[8]
;   ChineseTileState slots[8] @ 0x0203FF90 (64B)
ChsPitchCtrl                           equ 0x0203FF80  ; C: ADDR_CHS_PITCH_CTRL
ChsPitchSlots                          equ 0x0203FF90  ; C: ADDR_CHS_PITCH_SLOTS
; 遗留单槽（hook 未用，供 docs/config）；2026-08-23 起复用为首字存 EWRAM 变量：
;   mode1 动态 tile 分配游标（text_jp2chs AllocGlyphTiles）——引擎静态变量会落
;   BSS，而 game.bin 无运行时加载器（写 ROM 被忽略/读为垃圾），必须放 EWRAM。
ChineseTileState                       equ 0x0203FFF8  ; C: ADDR_GLYPH_ALLOC_NEXT
; CHS scratch 页游标表（2026-08-25）：{u16 tilemap_lo, u16 cursor} × 8。
; 扫描实证 0x0203FFD2-0x0203FFF7 无游戏字面量引用（FFD0/D1 为调色板覆盖变量）。
GlyphPageCurTab                        equ 0x0203FFD2  ; C: ADDR_GLYPH_PAGE_CURTAB
; DrawOptionMenuChoice 选中调色板覆盖（避开 FFF0/F7F8）
OptPaletteOverride                     equ 0x0203FFD0  ; C: ADDR_OPT_PALETTE_OVERRIDE
OptFgColor                             equ 0x0203FFD1  ; C: ADDR_OPT_FG_COLOR
; AXVJ gMenu @ IWRAM — InitMenu(left, top, n); Redraw prints ▶
GMenu                                  equ 0x03000618  ; C: ADDR_GMENU
; eBattleInterfaceGfxBuffer (AXVJ literal; docs/ref only — 门控 textMode==2)
BattleIfGfx                            equ 0x02020004  ; C: ADDR_BATTLE_IF_GFX

; --- Healthbox ---
; JP nick 遮罩：CpuSet 共享长度池 0x04000008→0x04000006（见 HookInOrigin/UpdateNickInHealthbox.s）
; 勿用美版 0x080451A0 / 错误 Δ 0x08045138（JP 上该址不是本函数）
UpdateNickInHealthbox                  equ 0x08042B14
UpdateNickInHealthbox_Pool             equ 0x08042C38
UpdateNickInHealthbox_Alt1_Pool        equ 0x08041760
UpdateNickInHealthbox_Alt2_Pool        equ 0x08042620

; --- HW / lib ---
CpuSet                                 equ 0x081B1294

; --- BUG-36: TM/HM 学习列表状态描述符（2026-12-06） ---
; DrawMonDescriptorStatus: 日版 0x08068EB8（美版 party_menu.c:1129 同构）
; gDescriptorMapPtrs: 函数字面量 0x0835058C（单打 0..5 / 双打 6..11）
; IsDoubleBattle: 0x0807593C（函数内 bl；符号表标 UNVERIFIED，已反汇编核对）
; Bug36_LabelPtrs: origin 8MB 尾部 0xFF 空洞 0x087FFF00（120B 文本/指针表，到 0x087FFF78；0x087FFF80 起为 PocketName）
DrawMonDescriptorStatus               equ 0x08068EB8
gDescriptorMapPtrs                    equ 0x0835058C  ; C: ADDR_DESC_MAP_PTRS
IsDoubleBattle                        equ 0x0807593C
Bug36_LabelPtrs                       equ 0x087FFF00  ; C: ADDR_BUG36_LABEL_PTRS
PocketName_LabelPtrs                  equ 0x087FFF80  ; C: ADDR_POCKET_LABEL_PTRS
PocketName_Params                     equ 0x087FFF94  ; C: ADDR_POCKET_PARAMS

; 训练家之眼：详情退回后 ListRedraw 需 Blank 右栏（旧 game.h 手工宏，补入源）
TeListNeedBlank                       equ 0x0203FF8C  ; C: ADDR_TE_LIST_NEED_BLANK

; --- C 层 ROM 地址（2026-12-21 从 C 裸地址收敛） ---
RomBase                                  equ 0x08000000  ; C: ADDR_ROM_BASE
RomEnd                                   equ 0x0A000000  ; C: ADDR_ROM_END
PokeNav_GetSome                          equ 0x080022EC  ; C: ADDR_GET_SOME
Text_InitWindowAndPrintText              equ 0x080030A8  ; C: ADDR_TEXT_INIT_PRINT
StringCopy                               equ 0x080042E8  ; C: ADDR_STRING_COPY
Menu_InitWindow                          equ 0x0806F158  ; C: ADDR_MENU_INIT_WINDOW
GetMonData                               equ 0x08039F24  ; C: ADDR_GET_MON_DATA
GetMonGender                             equ 0x0803987C  ; C: ADDR_GET_MON_GENDER
GetNature                                equ 0x0803C7DC  ; C: ADDR_GET_NATURE
Pokedex_NumToIndex                       equ 0x0803CB78  ; C: ADDR_POKEDEX_NUM_TO_INDEX
TradeSummaryName_Orig                    equ 0x08047684  ; C: ADDR_TRADE_SUMMARY_NAME_ORIG
ItemId_GetName                           equ 0x080A5378  ; C: ADDR_ITEM_GET_NAME
BerryBlender_MadeString                  equ 0x0804F274  ; C: ADDR_BERRY_BLENDER_MADE_STRING
BoxName_DrawName_JP                      equ 0x080925BC  ; C: ADDR_BOX_DRAW_NAME_JP
BoxName_RenderGlyph_JP                   equ 0x08092478  ; C: ADDR_BOX_RENDER_GLYPH_JP
PokeNav_GetMapNameString                 equ 0x080F6F1C  ; C: ADDR_GET_MAP_NAME
PokeNav_DetailLineFill                   equ 0x080EF5BC  ; C: ADDR_LINE2_FILL
PokeNav_TrainerEye_DescTable             equ 0x083B8E10  ; C: ADDR_TE_DESC_TABLE
PokeNav_TrainerEye_FormatListLine_LitRegOff equ 0x080F22DC  ; C: ADDR_TE_FORMAT_LIT_REG_OFF
PokeNav_TrainerEye_FormatListLine_LitTrainers equ 0x080F22E0  ; C: ADDR_TE_FORMAT_LIT_TRAINERS
PokeNav_TrainerEye_FormatListLine_LitCountOff equ 0x080F22E4  ; C: ADDR_TE_FORMAT_LIT_COUNT_OFF
PokeNav_TrainerEye_FormatListLine_LitClasses equ 0x080F22E8  ; C: ADDR_TE_FORMAT_LIT_CLASSES
SummaryScreen_PrintName                  equ 0x080F40E0  ; C: ADDR_SUMMARY_PRINT_NAME
SummaryScreen_DrawGlyphTilemap           equ 0x0809C348  ; C: ADDR_SUMMARY_DRAW_GLYPH
SummaryScreen_Task_InfoPage              equ 0x0809D7E4  ; C: ADDR_SUMMARY_TASK_INFO_PAGE
SummaryScreen_Task_DetailPage            equ 0x0809DAC0  ; C: ADDR_SUMMARY_TASK_DETAIL_PAGE
SummaryScreen_OtMatchOwner               equ 0x0809CE54  ; C: ADDR_OT_MATCH_OWNER
SummaryScreen_CopyLocation               equ 0x080F6FC0  ; C: ADDR_COPY_LOCATION
NatureNames                              equ 0x083971E8  ; C: ADDR_NATURE_NAMES
Font3GlyphTiles_JP                       equ 0x081B6D2C  ; C: ADDR_FONT3_JP
SpeciesNames_JP                          equ 0x081CA354  ; C: ADDR_SPECIES_NAMES_JP
SpeciesNames_CHS                         equ 0x089CA354  ; C: ADDR_SPECIES_NAMES_CHS
EggName_JP                               equ 0x081B5100  ; C: ADDR_EGG_NAME
Contest_MonNames                         equ 0x0839EE50  ; C: ADDR_CONTEST_MON_TABLE
Contest_TrainerNames                     equ 0x0839EE58  ; C: ADDR_CONTEST_TRAINER_TABLE
Contest_CopyStringWithColor              equ 0x080A9F58  ; C: ADDR_CONTEST_COPY_COLOR
PresetName_Rikuya                        equ 0x083E9640  ; C: ADDR_PRESET_NAME_RIKUYA
PresetName_Mutsumi                       equ 0x083E9658  ; C: ADDR_PRESET_NAME_MUTSUMI
PresetPlayerName_Table                   equ 0x08EC0000  ; C: ADDR_PRESET_PLAYER_NAME_TABLE
PlaceholderString_Handlers               equ 0x081BBAC8  ; C: ADDR_PLACEHOLDER_HANDLER_TABLE
PlaceholderString_Fallback               equ 0x083E941C  ; C: ADDR_PLACEHOLDER_FALLBACK
BattleTxt_TrainersBaseLit                equ 0x0811C618  ; C: ADDR_BATTLETXT_TRAINERS_BASE_LIT
Trade_Overworld_Template                 equ 0x081BB6C4  ; C: ADDR_TRADE_TPL_SOURCE

; --- .org 站点地址（2026-12-21 从简单 numeric .org 收敛）---
; patches/berry_blender_cn.asm
BerryBlenderCn_01                        equ 0x0804BA90
BerryBlenderCn_02                        equ 0x0804F210
BerryBlenderCn_03                        equ 0x0804F21C
BerryBlenderCn_04                        equ 0x081B50F8
BerryBlenderCn_05                        equ 0x081B5128
BerryBlenderCn_06                        equ 0x0804F01C
; patches/berry_tag_cn.asm
BerryTagCn_01                            equ 0x08141020
BerryTagCn_02                            equ 0x08141034
BerryTagCn_03                            equ 0x08141050
BerryTagCn_04                            equ 0x08EC4000
BerryTagCn_05                            equ 0x08EC4400
BerryTagCn_06                            equ 0x08EC4600
BerryTagCn_07                            equ 0x0814122E
BerryTagCn_08                            equ 0x081B50D0
BerryTagCn_09                            equ 0x0814132C
BerryTagCn_10                            equ 0x08141340
BerryTagCn_11                            equ 0x08141354
BerryTagCn_12                            equ 0x08141368
BerryTagCn_13                            equ 0x0814137C
; patches/bg3_radar.asm
Bg3Radar_01                              equ 0x083B5908
; patches/box_panel.asm
BoxPanel_01                              equ 0x08094AB0
BoxPanel_02                              equ 0x08098D4E
BoxPanel_03                              equ 0x08098D9C
BoxPanel_04                              equ 0x08098D58
BoxPanel_05                              equ 0x08098D56
BoxPanel_06                              equ 0x081BB4BB
BoxPanel_07                              equ 0x08094DDC
BoxPanel_08                              equ 0x08094E00
BoxPanel_09                              equ 0x08098D2C
BoxPanel_10                              equ 0x08098D60
BoxPanel_11                              equ 0x080949C8
BoxPanel_12                              equ 0x080949D0
BoxPanel_13                              equ 0x08EC5000
BoxPanel_14                              equ 0x08EC6000
BoxPanel_15                              equ 0x08098D94
BoxPanel_16                              equ 0x08098D44
BoxPanel_17                              equ 0x08098D98
BoxPanel_18                              equ 0x08094A1A
BoxPanel_19                              equ 0x08094D7C
BoxPanel_20                              equ 0x08094D62
BoxPanel_21                              equ 0x08094D70
; patches/contest_header_cn.asm
ContestHeaderCn_01                       equ 0x080BD3DC
ContestHeaderCn_02                       equ 0x081BADF0
ContestHeaderCn_03                       equ 0x08EC1000
ContestHeaderCn_04                       equ 0x08EC1800
ContestHeaderCn_05                       equ 0x08EC1900
ContestHeaderCn_06                       equ 0x08EC2000
; patches/contest_misc_cn.asm
ContestMiscCn_01                         equ 0x08694BC4
; patches/contest_moves_stride32.asm
ContestMovesStride32_01                  equ 0x0809CAF4
ContestMovesStride32_02                  equ 0x0809CBE4
ContestMovesStride32_03                  equ 0x080A78D0
ContestMovesStride32_04                  equ 0x08900000
; patches/dex_info_labels.asm
DexInfoLabels_01                         equ 0x0837BC5C
; patches/dex_search_bg.asm
DexSearchBg_01                           equ 0x08EC7000
DexSearchBg_02                           equ 0x0808E664
; patches/dex_search_types.asm
DexSearchTypes_01                        equ 0x08388454
DexSearchTypes_02                        equ 0x0838845C
DexSearchTypes_03                        equ 0x08388464
DexSearchTypes_04                        equ 0x0838846C
DexSearchTypes_05                        equ 0x08388474
DexSearchTypes_06                        equ 0x0838847C
DexSearchTypes_07                        equ 0x08388484
DexSearchTypes_08                        equ 0x0838848C
DexSearchTypes_09                        equ 0x08388494
DexSearchTypes_10                        equ 0x0838849C
DexSearchTypes_11                        equ 0x083884A4
DexSearchTypes_12                        equ 0x083884AC
DexSearchTypes_13                        equ 0x083884B4
DexSearchTypes_14                        equ 0x083884BC
DexSearchTypes_15                        equ 0x083884C4
DexSearchTypes_16                        equ 0x083884CC
DexSearchTypes_17                        equ 0x083884D4
; patches/dex_tabs_tiles.asm
DexTabsTiles_01                          equ 0x0837C0D4
; patches/hall_of_fame_name.asm
HallOfFameName_01                        equ 0x0813DEDE
HallOfFameName_02                        equ 0x081B50E0
HallOfFameName_03                        equ 0x081B50EC
HallOfFameName_04                        equ 0x0813DDDC
HallOfFameName_05                        equ 0x081B505C
HallOfFameName_06                        equ 0x081B517C
; patches/initialpoke.asm
InitialPoke_01                           equ 0x081053D0
InitialPoke_02                           equ 0x081053B2
InitialPoke_03                           equ 0x0810551C
InitialPoke_04                           equ 0x08105414
InitialPoke_05                           equ 0x08105486
InitialPoke_06                           equ 0x0810549A
InitialPoke_07                           equ 0x081054BA
InitialPoke_08                           equ 0x08105538
InitialPoke_09                           equ 0x081054E2
InitialPoke_10                           equ 0x081054FE
InitialPoke_11                           equ 0x0810544C
; patches/lv_healthbox.asm
LvHealthbox_01                           equ 0x0868F120
; patches/multichoice_width.asm
MultichoiceWidth_01                      equ 0x080B0790
; patches/naming_hint.asm
NamingHint_01                            equ 0x083A20B8
; patches/naming_labels.asm
NamingLabels_01                          equ 0x083A3464
NamingLabels_02                          equ 0x083A3468
; patches/nav_ab_maps.asm
NavAbMaps_01                             equ 0x083B53D0
NavAbMaps_02                             equ 0x083B53E8
NavAbMaps_03                             equ 0x083B52E0
NavAbMaps_04                             equ 0x083B52F8
NavAbMaps_05                             equ 0x083B5370
NavAbMaps_06                             equ 0x083B5388
NavAbMaps_07                             equ 0x083B5430
NavAbMaps_08                             equ 0x083B5448
NavAbMaps_09                             equ 0x083B5400
NavAbMaps_10                             equ 0x083B5418
NavAbMaps_11                             equ 0x083B53A0
NavAbMaps_12                             equ 0x083B53B8
NavAbMaps_13                             equ 0x083B5470
NavAbMaps_14                             equ 0x083B545C
NavAbMaps_15                             equ 0x083B5310
NavAbMaps_16                             equ 0x083B5328
; patches/nav_ribbon_desc_buf.asm
NavRibbonDescBuf_01                      equ 0x080EC848
NavRibbonDescBuf_02                      equ 0x080EC8D0
NavRibbonDescBuf_03                      equ 0x080EC914
NavRibbonDescBuf_04                      equ 0x080E9472
NavRibbonDescBuf_05                      equ 0x08398040
; patches/nav_title.asm
NavTitle_01                              equ 0x08655200
NavTitle_02                              equ 0x08655A00
NavTitle_03                              equ 0x080EA0E0
NavTitle_04                              equ 0x080EA0F4
NavTitle_05                              equ 0x081BB7BA
NavTitle_06                              equ 0x080EC2E0
; patches/party_back_button.asm
PartyBackButton_01                       equ 0x087EE038
; patches/party_fieldmove_names.asm
PartyFieldmoveNames_01                   equ 0x0837B374
PartyFieldmoveNames_02                   equ 0x0837B37C
PartyFieldmoveNames_03                   equ 0x0837B384
PartyFieldmoveNames_04                   equ 0x0837B38C
PartyFieldmoveNames_05                   equ 0x0837B394
PartyFieldmoveNames_06                   equ 0x0837B39C
PartyFieldmoveNames_07                   equ 0x0837B3A4
PartyFieldmoveNames_08                   equ 0x0837B3AC
PartyFieldmoveNames_09                   equ 0x0837B3B4
PartyFieldmoveNames_10                   equ 0x0837B3BC
PartyFieldmoveNames_11                   equ 0x0837B3C4
PartyFieldmoveNames_12                   equ 0x0837B3CC
PartyFieldmoveNames_13                   equ 0x0837B3D4
PartyFieldmoveNames_14                   equ 0x0837B3DC
; patches/party_status_icons.asm
PartyStatusIcons_01                      equ 0x0806A9FC
PartyStatusIcons_02                      equ 0x0806B3B0
; patches/pc_item_name_spacing.asm
PcItemNameSpacing_01                     equ 0x08135776
PcItemNameSpacing_02                     equ 0x081357A8
PcItemNameSpacing_03                     equ 0x081357C8
PcItemNameSpacing_04                     equ 0x081B50D8
; patches/pc_storage_zh.asm
PcStorageZh_01                           equ 0x08EC5000
PcStorageZh_02                           equ 0x0838C320
; patches/pcbox_boxname.asm
PcboxBoxname_01                          equ 0x08096D8C
PcboxBoxname_02                          equ 0x08096F24
; patches/player.asm
Player_01                                equ 0x083E9640
Player_02                                equ 0x083E9658
; patches/player_pc.asm
PlayerPc_01                              equ 0x080B0DA4
PlayerPc_02                              equ 0x080B0DB4
; patches/pokedex.asm
Pokedex_01                               equ 0x0808AA00
Pokedex_02                               equ 0x0808AA24
Pokedex_03                               equ 0x0808AB34
Pokedex_04                               equ 0x0808ABDA
Pokedex_05                               equ 0x0808ABFE
Pokedex_06                               equ 0x0808ACCA
Pokedex_07                               equ 0x0808B72C
DexListPanelMap_01                       equ 0x0837BA50
DexListHighlight_01                      equ 0x0837BBA0
; tileset 0x0837C0D4 压缩流 2608B 后预留尾 8B（原槽 2654B/至 0x0837CB34）
PokedexDexNum_Stub                       equ 0x0837CB2C
; patches/save_menu.asm
SaveMenu_01                              equ 0x08091312
SaveMenu_02                              equ 0x08091324
SaveMenu_03                              equ 0x0809134E
SaveMenu_04                              equ 0x0809139A
SaveMenu_05                              equ 0x080913B2
SaveMenu_06                              equ 0x080913B8
SaveMenu_07                              equ 0x080913F2
SaveMenu_08                              equ 0x08091404
SaveMenu_09                              equ 0x080913D0
SaveMenu_10                              equ 0x080913E2
SaveMenu_11                              equ 0x0809140A
SaveMenu_12                              equ 0x0809141C
SaveMenu_13                              equ 0x08091446
SaveMenu_14                              equ 0x08091456
SaveMenu_15                              equ 0x08091468
SaveMenu_16                              equ 0x08091492
; patches/search_detail_tail.asm
SearchDetailTail_01                      equ 0x080EB466
SearchDetailTail_02                      equ 0x081B519C
; patches/search_row_tail.asm
SearchRowTail_01                         equ 0x080EBD08
; patches/shop_money_shift.asm
MoneyPrintLeft_01                        equ 0x080B2FDC
; patches/shop_price_shift.asm
ShopPriceShift_01                        equ 0x080AF1AA
ShopSellPriceLeft_01                     equ 0x080A29BA
ShopDecoPriceShift_01                    equ 0x080AF1E2
; patches/slots_bottom_bar.asm
SlotsBottomBar_01                        equ 0x083C893C
SlotsBottomBar_02                        equ 0x083C9F7C
; patches/start_menu.asm
StartMenu_01                             equ 0x081DA780
StartMenu_02                             equ 0x08090EF0
StartMenu_03                             equ 0x08090F3C
StartMenu_04                             equ 0x08090FAA
StartMenu_05                             equ 0x080077A0
StartMenu_06                             equ 0x081BC164
; 开始菜单扩宽 1 列容纳「宝可导航」（窗口 left 22→21 / 文本 left 24→23 / 光标 left 23→22）
StartMenu_Width_01                       equ 0x0806E518
StartMenu_Width_02                       equ 0x0806E490
StartMenu_Width_03                       equ 0x0806E556
; patches/summary_contest_box.asm
SummaryContestBox_01                     equ 0x0809DD02
SummaryContestBox_02                     equ 0x0809DD1E
SummaryContestBox_03                     equ 0x0809DD22
SummaryContestBox_04                     equ 0x0809DD54
SummaryContestBox_05                     equ 0x0809DD8C
SummaryContestBox_06                     equ 0x0809DE5C
SummaryContestBox_07                     equ 0x0809DD8E
SummaryContestBox_08                     equ 0x08398000
SummaryContestBox_09                     equ 0x0880F000
; patches/summary_name.asm
SummaryName_01                           equ 0x0809D242
SummaryName_02                           equ 0x0809D274
; patches/summary_name_pos.asm
SummaryNamePos_01                        equ 0x0809E602
SummaryNamePos_02                        equ 0x0809D24C
SummaryNamePos_03                        equ 0x0809E604
SummaryNamePos_04                        equ 0x0809C47A
SummaryNamePos_05                        equ 0x0809C47C
SummaryNamePos_06                        equ 0x0809C482
SummaryNamePos_07                        equ 0x0809C486
SummaryNamePos_08                        equ 0x0809C488
SummaryNamePos_09                        equ 0x0809C49E
SummaryNamePos_10                        equ 0x0809C4B2
SummaryNamePos_11                        equ 0x0809C3C4
SummaryNamePos_12                        equ 0x0809C3CA
SummaryNamePos_13                        equ 0x0809C980
SummaryNamePos_14                        equ 0x0809D844
SummaryNamePos_15                        equ 0x0809D8B0
SummaryNamePos_16                        equ 0x0809DA20
SummaryNamePos_17                        equ 0x0809DA4C
SummaryNamePos_18                        equ 0x0809DA50
SummaryNamePos_19                        equ 0x0809DA54
SummaryNamePos_20                        equ 0x0809DA66
SummaryNamePos_21                        equ 0x0809DA6A
SummaryNamePos_22                        equ 0x0809E536
; patches/summary_pages_cn.asm
SummaryPagesCn_01                        equ 0x08208900
SummaryPagesCn_02                        equ 0x087F0288
SummaryPagesCn_03                        equ 0x087F0894
SummaryPagesCn_04                        equ 0x083A8500
SummaryPagesCn_05                        equ 0x0809A874
SummaryPagesCn_06                        equ 0x0809A8AC
; patches/trainer_card_back_labels.asm
TrainerCardBackLabels_01                 equ 0x08090B5A
TrainerCardBackLabels_02                 equ 0x08090B60
TrainerCardBackLabels_03                 equ 0x08090B78
TrainerCardBackLabels_04                 equ 0x08090C16
TrainerCardBackLabels_05                 equ 0x08090C1C
TrainerCardBackLabels_06                 equ 0x08090C44
TrainerCardBackLabels_07                 equ 0x08090CA2
TrainerCardBackLabels_08                 equ 0x08090CA8
TrainerCardBackLabels_09                 equ 0x08090CD0
TrainerCardBackLabels_10                 equ 0x08090D2E
TrainerCardBackLabels_11                 equ 0x08090D34
TrainerCardBackLabels_12                 equ 0x08090D54
TrainerCardBackLabels_13                 equ 0x08090D96
TrainerCardBackLabels_14                 equ 0x08090D9C
TrainerCardBackLabels_15                 equ 0x08090DB4
TrainerCardBackLabels_16                 equ 0x08090DE2
TrainerCardBackLabels_17                 equ 0x08090DF6
TrainerCardBackLabels_18                 equ 0x08090DFC
TrainerCardBackLabels_19                 equ 0x08090E1C
; patches/trainer_card_back_title.asm
TrainerCardBackTitle_01                  equ 0x08810000
TrainerCardBackTitle_02                  equ 0x08090B12
TrainerCardBackTitle_03                  equ 0x08090B18
TrainerCardBackTitle_04                  equ 0x08090B46
TrainerCardBackTitle_05                  equ 0x08090B50
; patches/trainer_card_front_cn.asm
TrainerCardFrontCn_01                    equ 0x0838852C
TrainerCardFrontCn_02                    equ 0x0838A0C0
TrainerCardFrontCn_03                    equ 0x0838AA20
; patches/trainer_name.asm
TrainerName_01                           equ 0x080046D4
TrainerName_02                           equ 0x0811C684
; src/bag/hooks_origin.s
BagHooksOrigin_01                        equ 0x080A0A52
BagHooksOrigin_02                        equ 0x080A0AF2
BagHooksOrigin_03                        equ 0x080A0BA8
BagHooksOrigin_04                        equ 0x0809FEB0
BagHooksOrigin_05                        equ 0x0809FEB4
BagHooksOrigin_06                        equ 0x0809FDC0
BagHooksOrigin_07                        equ 0x08215284
BagHooksOrigin_08                        equ 0x0809FDEA
BagHooksOrigin_09                        equ 0x082152A0
; src/battle/hooks_origin.s
BattleHooksOrigin_01                     equ 0x08042440
BattleHooksOrigin_02                     equ 0x081B5060
BattleHooksOrigin_03                     equ 0x08042536
BattleHooksOrigin_04                     equ 0x081B5070
BattleHooksOrigin_05                     equ 0x080425CC
BattleHooksOrigin_06                     equ 0x081B5080
BattleHooksOrigin_07                     equ 0x0804264A
BattleHooksOrigin_08                     equ 0x081B5088
BattleHooksOrigin_09                     equ 0x0811C776
BattleHooksOrigin_10                     equ 0x0811C7AA
BattleHooksOrigin_11                     equ 0x0811C7B0
BattleHooksOrigin_12                     equ 0x081B50E4
BattleHooksOrigin_13                     equ 0x08042436
BattleHooksOrigin_14                     equ 0x081B504C
BattleHooksOrigin_15                     equ 0x0811C9E2
BattleHooksOrigin_16                     equ 0x081B5090
BattleHooksOrigin_17                     equ 0x0811CA82
BattleHooksOrigin_18                     equ 0x0811CA9A
BattleHooksOrigin_19                     equ 0x0811CAA0
BattleHooksOrigin_20                     equ 0x0811CA2A
BattleHooksOrigin_21                     equ 0x0811D164
BattleHooksOrigin_22                     equ 0x0811D3B2
BattleHooksOrigin_23                     equ 0x081B5098
BattleHooksOrigin_24                     equ 0x081B50C8
BattleHooksOrigin_25                     equ 0x081B50A8
BattleHooksOrigin_26                     equ 0x081B50B8
BattleHooksOrigin_27                     equ 0x0811CA60
BattleHooksOrigin_28                     equ 0x081B5020
; src/contest/hooks_origin.s
ContestHooksOrigin_01                    equ 0x080BE40E
ContestHooksOrigin_02                    equ 0x081B5068
ContestHooksOrigin_03                    equ 0x080BE678
ContestHooksOrigin_04                    equ 0x080BD49C
ContestHooksOrigin_05                    equ 0x080A9F98
ContestHooksOrigin_06                    equ 0x080AA028
ContestHooksOrigin_07                    equ 0x080A80F4
ContestHooksOrigin_08                    equ 0x080A8896
ContestHooksOrigin_09                    equ 0x080A89D4
ContestHooksOrigin_10                    equ 0x080A8B10
ContestHooksOrigin_11                    equ 0x080A8CC6
ContestHooksOrigin_12                    equ 0x080A8FD0
ContestHooksOrigin_13                    equ 0x080A8FDA
ContestHooksOrigin_14                    equ 0x080A90EE
ContestHooksOrigin_15                    equ 0x080A9270
ContestHooksOrigin_16                    equ 0x080A962C
ContestHooksOrigin_17                    equ 0x080ACDC2
ContestHooksOrigin_18                    equ 0x080BDC12
ContestHooksOrigin_19                    equ 0x080BDC20
ContestHooksOrigin_20                    equ 0x080BF842
ContestHooksOrigin_21                    equ 0x080BF866
ContestHooksOrigin_22                    equ 0x080BF93C
ContestHooksOrigin_23                    equ 0x080BF97C
ContestHooksOrigin_24                    equ 0x080BFF8E
ContestHooksOrigin_25                    equ 0x080BFF9C
ContestHooksOrigin_26                    equ 0x081B5078
; src/party/hooks_origin.s
PartyHooksOrigin_01                      equ 0x0806B288
PartyHooksOrigin_02                      equ 0x0806B28C
PartyHooksOrigin_03                      equ 0x0806B2AE
PartyHooksOrigin_04                      equ 0x081B5150
PartyHooksOrigin_05                      equ 0x081B5100
; src/pokedex/hooks_origin.s
PokedexHooksOrigin_01                    equ 0x0808AD44
PokedexHooksOrigin_02                    equ 0x0808DCBC
; src/summary/hooks_origin.s
SummaryHooksOrigin_01                    equ 0x0809C3D6
SummaryHooksOrigin_02                    equ 0x0809C4A8
SummaryHooksOrigin_03                    equ 0x0809C4C0
SummaryHooksOrigin_04                    equ 0x0809C4D4
SummaryHooksOrigin_05                    equ 0x0809C3A0
SummaryHooksOrigin_06                    equ 0x081B5110
SummaryHooksOrigin_07                    equ 0x081B50F0
SummaryHooksOrigin_08                    equ 0x08077C3E
SummaryHooksOrigin_09                    equ 0x081B5130
; src/text/hooks_origin.s
TextHooksOrigin_01                       equ 0x0806F16C
TextHooksOrigin_02                       equ 0x08002C6A
TextHooksOrigin_03                       equ 0x081B5180
; src/trade/hooks_origin.s
TradeHooksOrigin_01                      equ 0x0804806C
TradeHooksOrigin_02                      equ 0x080925BC
TradeHooksOrigin_03                      equ 0x08047916
TradeHooksOrigin_04                      equ 0x081B5106
TradeHooksOrigin_05                      equ 0x080478C8
TradeHooksOrigin_06                      equ 0x080478CC
TradeHooksOrigin_07                      equ 0x0804755C
TradeHooksOrigin_08                      equ 0x081B5148

; --- Safari 战斗四格菜单中文排版（12px 字宽避开光标格）---
SafariMenu_LeftConst                   equ 0x0812699E
BattleCursorClear                      equ 0x0802B828
BattleCursorDraw                       equ 0x0802B7F0
BattleTypeFlags                        equ 0x02023758  ; C: ADDR_BATTLE_TYPE_FLAGS
SafariSpritesBase                       equ 0x02020004  ; C: ADDR_SAFARI_SPRITES_BASE
DisplayedStringBattle                   equ 0x0202362C  ; C: ADDR_DISPLAYED_STRING_BATTLE
NumSafariBalls                          equ 0x02038504  ; C: ADDR_NUM_SAFARI_BALLS
SafariBallsPtrSite                      equ 0x08042B80  ; C: ADDR_SAFARI_BALLS_PTR_SITE
SafariBallsLeftPtrSite                  equ 0x08042CE8  ; C: ADDR_SAFARI_BALLS_LEFT_PTR_SITE
SafariSuffixPtrSite                     equ 0x08042CF0  ; C: ADDR_SAFARI_SUFFIX_PTR_SITE
RenderTextHandleBold                    equ 0x08002CC0  ; C: ADDR_RENDER_TEXT_HANDLE_BOLD
StringAppendLow                         equ 0x08004308  ; C: ADDR_STRING_APPEND_LOW
ConvertIntLow                           equ 0x080043DC  ; C: ADDR_CONVERT_INT_LOW
GetHealthboxElementGfxPtr               equ 0x08040EF8  ; C: ADDR_GET_HEALTHBOX_ELEMENT_GFX_PTR
ObjVram0                                equ 0x06010000  ; C: ADDR_OBJ_VRAM0
SafariInfo_Line1Entry                   equ 0x08042B14
SafariInfo_Line2Entry                   equ 0x08042C44
