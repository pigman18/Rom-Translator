# 116 — PC 道具存储场景与中文名越界/占位符行宽修复（2026-12-20）

## 1. 场景

- 场景脚本：`bot/scenes/POKEMON_RUBY_AXVJ00/pc_item_storage.lua`
- 默认存档：`bot/scenes/POKEMON_RUBY_AXVJ00/saves/pc_item_storage.sav`
  （自家 2F `map=1:1`、落点 `(4,2)`；`saves/scene_saves.json` 已登记
  `pc_item_storage → pc_item_storage.sav`）。
- 运行：
  ```powershell
  python bot/run.py POKEMON_RUBY_AXVJ00 pc_item_storage
  ```
- 流程：读档落在自家 2F → 走到电脑前按 A → 开机文本（`pc_boot`）→ 电脑主菜单
  （`pc_menu_item/mail/decor/off` 四项底部提示）→ 道具存储子菜单（取走/存储/丢弃/返回
  四项）→ 进入背包列表（`DISPCNT=0x1740` 硬闸门）选第 6 项「PP多项全补剂」→
  寄存 21 个结果 → 取走 10 个结果 → 丢弃 11 个确认与结果 → 返回主菜单 → 装饰物品
  子菜单（4 项）→ 关闭电脑回到房间。
- 说明图：`images/POKEMON_RUBY_AXVJ00/pc_item_storage_20261220.png`
  （2x NEAREST，4×3 共 12 格：起始/开机文本/主菜单/取走子菜单/背包菜单/
  数量询问 ×21/寄存结果/取走结果/丢弃确认/丢弃结果/装饰子菜单/关机后房间）。

### 最新采集（名称列 FC14 修复后）

| 项 | 值 |
|---|---|
| 采集时间戳 | `20261220T103043_352446` |
| 帧数 | 127 对（origin/translated 两侧 `[PROVE] OK`，exit 0） |
| 产物 ROM SHA256 | `6d34a8a7f43e9b9ed4fd516916d060cde17a522c6704d39d08ac8c1ce7bd676a` |
| 关键帧 | 001 起始、008 开机文本、009 主菜单、013 取走子菜单、023 寄存列表、032 数量询问 ×21、041 寄存结果、067 取走结果、094 丢弃确认、103 丢弃结果、115 装饰子菜单、127 关机后房间 |

2026-12-20 追加名称列 72px 溢出修复（见 §6）后的最新采集；此前根因一/二的
GDB、帧 041 与数量 3 探针验收记录保留在 §2/§5 作为历史证据。

另用临时探针（已删除）按用户截图数量 3 验证：寄存结果帧显示
`存放了3个 / PP多项全补剂。`（寄存 1 个临时探针亦显示 `存放了1个 / PP多项全补剂。`）；结果框 033–041、059–067、086–094、095–103 共 36 帧
逐帧生成说明框联系图检查，文字均完整。

## 2. 问题与根因（GDB + 反汇编实证）

用户 mGBA 截图（数量 3）与修复前采集均显示：结果框第一行数量后出现异常字形，
第二行 `PP多项全补 。` 缺「剂」、句号左移压住末字右半。

### 2.1 游戏侧：JP 字符串变量只有 20B，中文道具名越界写坏

- `GetExpandedPlaceholder @0x080046D4` 跳转表 `0x081BBAC8` 对应：

  | 占位符 | 函数 | 返回地址 | 容量 |
  |---|---|---|---|
  | `\02` | `0x0800463D` | `0x020231F0`（gStringVar1） | 0x14 = 20B |
  | `\03` | `0x08004645` | `0x02023204`（gStringVar2） | 0x14 = 20B |
  | `\04` | `0x0800464D` | `0x02023218`（gStringVar3） | 0x14 = 20B |

- 中文 F7 为 4B/字：`PP多项全补剂` = `ca ca`(PP) + 5×4B + `ff` = 23B。
  `CopyItemName @0x080A4CC8` 内 `StringCopy` 写入 gStringVar1 溢出 3B 至
  gStringVar2 起始；随后 `ConvertIntToDecimalStringN(gStringVar2, ...)` 的数量
  字符串覆盖了末字「剂」的 `F7 00 05 AC`。
- 基线 GDB 写监视 `0x02023204`（`pc_item_storage`，translated 侧）实测：
  - `PC=0x080042F0 LR=0x080A4CFC`（StringCopy/CopyItemName，栈 `+08=0x080A2C40`）
    写入溢出字节；
  - 随后 `PC=0x08004452 LR=0x08004412`（ConvertIntToDecimalStringN；栈调用点
    `0x080A2C50` 寄存、`0x081353CA` 取走、`0x08135464` 丢弃确认）写回 gStringVar2。
  - 基线帧 041 RAM：`0x020231F0 = ca ca f7 00 03 85 ... f7 00 a3 a2 ff`（末字
    `05 ac` 已被数量「21」的 `a3 a2` 覆盖）。

### 2.2 共享渲染器：tm0/tm1/tm2 占位符展开时行像素宽度未连续记账

- 旧 `PrintNextChar_hook.c::grid_width_adv` 按「当前源串从开头到 index」重算像素
  宽度；`FD xx` 占位符在串中只占 2B，运行时通过 `sub_8002FA0` 递归进入展开串：
  1. 展开子串 `index=0` 时 `wpx` 从 0 重新起算，没有继承外层行像素偏移（如行首
     已有 3 个汉字时，展开的数字从 phase 0 开始，比真实起点左 4px）；
  2. 回到外层后，外层后续字符计算宽度时把 `FD xx` 只按 8px 计，而实际展开项
     宽度可能为 76px（5 个汉字 + PP），相位错 4px。
- tm3 已在 BUG-25 用 `WIN_TILE_OFFSET(0x18)` 保存真实像素游标；tm0/tm1/tm2
  未推广。背包/PC 描述窗实际使用的模板为：
  - 帧 041（背包结果说明窗）：`0x081BB544`，`textMode=1`；
  - 帧 067/103（PC 存取的说明窗）：`0x081BB46C`，`textMode=3`（tm3 已正常）。
- 基线 GDB `PrintNextChar` 追踪（帧 41 同窗口 `win=0x0202E658`、`textMode=1`、
  `curX=1, curY=13`）：
  - 模板 `0x08E4C92C` 行1 `存放了 FD 03 个`：写「个」前外层 `curTX=4`，进入
    gStringVar2 递归时 `index=0` 仍为 `curTX=4`；旧实现使数字相位重置。
  - 行2 `FD 02 。`：进入 gStringVar1 递归后返回外层，句号前 `curTX=9`，旧实现
    句号相位算错，压住「剂」右半（基线帧 041 句号墨迹 `x80..83`，正确应为
    `x84..87`）。

### 2.3 第三方日版汉化 ROM 对照（只读参考）

- `roms/translated/红宝石日版汉化0.6.gba`（16MB，SHA256 `f2a4ea06...`）：
  `0x080032F8` 的 PrintNextChar hook 指向自定义引擎 `0x0886B094`；中文每字
  3B（`F7 lo hi`），并在 `0x08900000` 维护字符串/字形表；道具结构 `name` 字段
  改为 3B 间接引用 token（如 `F7 24 00 FF`），显示时展开为完整字符串
  （`PP多项全补剂` 对应字符串在 `0x089041DC`，18B）。
- 同存档用 bot `pc_item_storage --translated 红宝石日版汉化0.6.gba`
  （时间戳 `20261220T085741_428316`）127 对帧，帧 041 显示
  `存入了21个 / PP多项全补剂。`，无缺字。该对照说明根因在「名称容量」与
  「占位符展开后的真实像素宽度记账」，不是单纯显示层清理问题。

## 3. 修复

1. **游戏侧字符串变量扩容重定位**（`hook/patches/stringvar_buffers_reloc.asm`）：
   - gStringVar1 `0x020231F0` → `0x0203F800`
   - gStringVar2 `0x02023204` → `0x0203F900`
   - gStringVar3 `0x02023218` → `0x0203FA00`
   - 每块 0x100 字节（256B，与 EN 版容量一致）。新址 `0x0203F800..0x0203FAFF`
     在工程 8093 份 Ruby 采集（除第三方对照 ROM 的 30 帧）中恒零、两版 origin ROM 无字面量引用，
     且避开 `0x0203FC00+` 文本引擎注册表。
   - 全 ROM 4B 对齐字面量 403 处重指（gStringVar1 244、gStringVar2 117、
     gStringVar3 42；排除 `0x082A60D4` 脚本文本数据内偶合）；Sapphire
     403/403 按 `rs_hook_port.py` 映射后原字节一致。
   - `SummaryScreen_PrintTrainerMemo_hook.c` 的 `ADDR_GSTRING_VAR1` 同步新址。
2. **共享文本引擎真实行像素游标**：
   - `game.h` 增加 `WIN_LINE_WPX = 0x1E`（Window padding 两字节）。
   - `text_tile.c::TextTile_Register`（InitTextPrinter 入口）归零；
     `text_control.c::grid_control` 在 `FE` 换行与 `FB` 翻页归零；
     `PrintNextChar_hook.c` 删除 `grid_width_adv`，tm0/tm1/tm2 每画一个字按实际
     advance 累加（F7 Normal 12 / Small 10，PCS 8）；FD 占位符递归继承并回写同一
     行游标；tm3 保持既有 `WIN_TILE_OFFSET` 真实像素游标。
   - 与 BUG-25 的 tm3 修复同一原则：「谁画谁记账」，不再从源串反推相位。

## 4. 架构门禁 7 问与 6 项验收

1. 问题函数：游戏侧为 `CopyItemName @0x080A4CC8` / `StringCopy @0x080042E8` 与
   `ConvertIntToDecimalStringN @0x080043DC`（写 20B gStringVar）；渲染侧为
   `PrintNextChar @0x080032F8` 的 `grid_width_adv`（tm0/tm1/tm2 相位来源）。
2. 调用链：`item_menu`/`player_pc` → CopyItemName 写 gStringVar1 → ConvertInt 写
   gStringVar2 → `Menu_PrintText`/`ItemStorage_PrintItemPcResponse` →
   PrintNextChar → `FD` 状态 → stock `sub_8002FA0` 递归展开 → `grid_draw/emit`。
3. 长度/范围现状：gStringVar1/2/3 各 0x14(20B)（GetExpandedPlaceholder 返回
   0x020231F0/204/218）；渲染行宽用「当前源串前缀」计算。
4. 汉化后失效原因：F7 中文 4B/字，5 字道具名 23B 超 20B；FD 占位符展开后
   子串与外层前缀都不等于源串字节宽（中文 12px/字、PCS 8px）。
5. 修复层：游戏侧按原地址引用全量重指扩容（同 EN 版容量）；渲染侧把 tm3 已有
   的「真实像素游标」推广到 tm0/tm1/tm2，均在原函数/原数据结构层修改。
6. 原函数与调用链：未绕过 CopyItemName/ConvertInt/PrintNextChar 流程；未新增
   第二套绘制/清理；`grid_width_adv` 删除后由同一 PrintNextChar 路径累加。
7. 状态一致性：行游标在 InitTextPrinter/换行 FE/翻页 FB/新串首字归零；占位符
   递归继承外层值；未改变原版日文/英文文本编码与模板结构；tm3 逻辑不变。

6 项验收：未新增清理/重复绘制；无场景文本特判；只改原问题函数与数据地址；
保留原渲染调用链；两游戏构建 exit 0、回归场景通过；日文 origin 同位置仍由
原版路径显示（未改动原版模板字节）。

## 5. 验收与边界

- Ruby 标准命令重建 exit 0、`rows_writer errors=0`，产物 SHA256
  `03f9caf6548515df7c9ccaeb7d6275beb70d43c698c62460664db435326b0703`。
- `pc_item_storage` 127 对帧采集（`20261220T090517_202603`）两侧 PROVE OK：
  - 帧 033–041（寄存）、059–067（取走）、086–094（丢弃确认）、095–103（丢弃结果）
    共 36 帧说明框联系图逐帧查看：`存放了21个 / PP多项全补剂。`、
    `取走了10个 / PP多项全补剂。`、`确定丢掉11个 / PP多项全补剂吗？`、
    `丢掉了11个 / PP多项全补剂。` 全部完整；
  - 帧 041 第二行墨迹延伸到 x87，句号在 `x84..87`；帧 RAM 新缓冲
    `0x0203F800` 含完整 `PP多项全补剂`，`0x0203F900` 含数量 `21`；
  - 单数临时探针（已删除）帧显示 `存放了1个 / PP多项全补剂。`。
- Ruby 回归 15 个场景 exit 0：`start_menu`、`save`、`pokemon_menu`、`bag`、
  `bag_pockets`、`pc_storage`、`dex`、`shop`、`dex_search`、`summary_pokerus`、
  `battle_trainer_names`、`newgame_name_male`、`ui_sweep`、`options_sweep`、
  `pc_item_storage`。与修改前基线逐帧像素对比：`start_menu/save/pokemon_menu/
  bag_pockets/dex/summary_pokerus/battle_trainer_names/newgame_name_male` 0 像素差；
  `bag` 30 帧、`dex_search` 1 帧仅底部红色下箭头动画变化，无文本变化。
- 两个失败场景（均为场景/时序问题，不是产物崩溃）：
  - `battle_dialog`：origin 侧 `await 0x0000@0x04000000` 超时，未进入 translated 侧；
  - `page_sweep`：脚本 `page_sweep.lua:60 attempt to call a nil value (field 'run')`。
- Sapphire：在端口映射后的 staging 中重编 `hook/out/game.bin`（27,668B）并重建
  exit 0，产物 SHA256 `5767b6f0ac4b8ba92f39e6cf950b3413e99118b4c517e4bb5145a5a8fda5ba28`；403 处地址映射与 Sapphire origin 原字节
  403/403 一致，产物旧地址字面量 0（var2 仅存 1 处脚本文本偶合）；Sapphire
  `bag` 场景 263 对帧（`20261220T093013_269809`，两侧 PROVE OK，exit 0），与
  修改前基线逐帧像素 0 差；Sapphire 同步 `pc_item_storage` 场景/存档后采集
  127 对帧（`20261220T094121_346813`，两侧 PROVE OK，exit 0），与 Ruby 修复版
  127/127 帧 0 像素差，说明图与 Ruby 逐像素一致（说明文档
  `docs/POKEMON_SAPP_AXPJ00/02-pc_item_storage场景与电脑道具文案同步-20261220.md`）。
- 未验证：未实机验证；`ui_sweep` 296 帧未逐帧人工看完（仅 exit0 与场景结果）；
  tm0 无专门场景逐帧验收（与 tm1/tm2 共用同一行游标逻辑，随回归场景扫描）；
  未修复 `page_sweep` 脚本错误与 `battle_dialog` 场景时序失败。

## 6. PC 道具列表名称列 72px 溢出修复（2026-12-20 追加）

### 6.1 现象

用户截图与修复前采集帧 067/103 的电脑道具列表首行显示
`▶PP多项全补剂× 21` / `▶PP多项全补剂× 11`：名称末字「剂」与右侧 `×`、数量列
紧贴/重叠；帧 067 名称像素到 x200 之后，`×` 墨迹占 x201..205。

### 6.2 根因

- 名称列左起 `left=0x10`（x128），数量列 helper `0x080A071C` 用 `left=0x19`
  （x200），名称列可用宽 **72px**（x128..199）。
- 中文 F7 字 12px、PCS 单字节默认 8px：`PP`（2×8=16）+ 5 汉字（5×12=60）= 76px，
  超出 72px 4px，直接压到数量列。
- PC 列表三处名称绘制调用点（普通/钥匙/招式学习器路径）最终都走
  `bl 0x0806F16C Menu_PrintText`（`0x08135776` / `0x081357A8` / `0x081357C8`）；
  `PrintNextChar_hook.c` 的 tm3 后端 `grid_draw_pcs`/`grid_emit_tm3` 对 PCS 固定
  8px advance；`text_control.c::grid_ext_ctrl` 把原版 `FC 0x14`
  （pokeruby `EXT_CTRL_CODE_MIN_LETTER_SPACING`）当作普通单参控制码跳过，未生效。
- 第三方日版汉化 ROM 对照（`roms/translated/红宝石日版汉化0.6.gba`，只读）：
  `PP` 仍是日文码 `CA CA`，其自定义 P 字形墨迹 **5×9px、步进 6px**，
  `PP多项全补剂` = 2×6 + 5×12 = **72px** 正好占满名称列；同帧数字/`×`/玩家名
  R/o/C 仍与原版 8px 字宽一致。不是更换了中文字库。

### 6.3 修复

1. 文本引擎支持原版 `FC 14` 半角色距：
   - `game.h` 增加 `WIN_PCS_SPACING = 0x08`（`Text_InitWindow` 已清零；
     `TextTile_Register` 同一处也显式归零）。
   - `text_control.c::grid_ext_ctrl` 的 `FC 0x14` 改为设置 `WIN_PCS_SPACING` 参数字节
     （仍按 1 参数计宽，`fc_arg_count` 不变）；`FC 14 00` 复位为默认 8px。
   - `text_draw.c` 增加 `grid_pcs_advance`：仅 tm3 且 spacing 在 1..8 时返回该值，
     否则回退 8px；`grid_draw_pcs` 保持字模 8px 覆盖列数 `ncols` 不变，仅把
     `delta=(phase+adv)>>3` 与 `emit` 的 `adv_px` 改成实际步进；tm3 的空格/跳过
     同步按该步进推进。中文 F7 路径（`grid_draw_chs`）完全不变，仍 12px。
2. 游戏侧包装列表名称打印（不改共享渲染器场景判断）：
   - 新增 `hook/src/text/ItemStorageName_hook.c::ItemStorage_PrintItemName_C`：
     在栈上构造 `FC 14 06 + 原名称串 + FC 14 00 + FF` 后原样调用
     `Menu_PrintText`（保留 r1/r2）。（原串上限检查 64B，足够最长名称。）
   - 新增 `hook/patches/pc_item_name_spacing.asm`：把三处 `Menu_PrintText`
     调用点改跳 `0x081B50D8` 跳板（Ruby；Sapphire port 映射为 `0x081B5068`）→ C 包装。
   - 跳板槽来源：原先 `0x0811C776` / `0x0811C7AA` 分别调用
     `NickSlot_Tramp`/`NickSlot2_Tramp`，两处跳板机器码完全相同（同指
     `NickSlot_Hook`）；把 `0x0811C7AA` 改为直接 `bl NickSlot_Tramp` 后释放
     `0x081B50D8` 这 8B 空槽（Ruby/Sapphire 映射后均零空洞）。
   - `build.bat` 增加编译/链接目标与 `game_syms.asm` 导出符号；两版 `out/game.bin`
     重新编译为 27,908B（Ruby 与 Sapphire 编译产物各自对应端口地址）。

### 6.4 架构门禁 7 问与 6 项验收

1. 问题函数：三段 `ItemStorage_*` 名称绘制（`0x0813575C/5798/57B4`）的
   `Menu_PrintText` 调用点；渲染侧为 `text_draw.c` tm3 PCS 步进与
   `text_control.c` 的 `FC 14` 控制码。
2. 调用链：`ItemStorage_DrawItemList` → `ItemStorage_DrawItemName`（及 key/TM
   两支） → `Menu_PrintText` → 文本引擎 tm3 → `grid_draw_pcs`/`grid_emit_tm3`；
   未绕过任何原有流程。
3. 长度/范围现状：名称列 x128..199（72px）；数量列 x200 起；中文 12px/PCS 8px。
4. 汉化后失效原因：`PP多项全补剂` = 16+60=76px > 72px；原版 `FC 14` 在当前引擎
   未实现，无法在游戏侧缩短半角步进。
5. 修复层：原版语义 `FC 14` 在引擎控制码层实现；列表三处打印点由游戏侧包装
   字符串，不在 `PrintNextChar` 加场景分支、不清屏、不重复绘制。
6. 原函数与调用链：保留 `Menu_PrintText` 及 tm3 绘制路径；`grid_draw_pcs` 仍按
   8px 字模覆盖列数落址，仅改 advance 记账；未新增第二套绘制/清屏流程。
7. 状态一致性：`WIN_PCS_SPACING` 随 `Text_InitWindow` 清零，字符串尾部
   `FC 14 00` 复位；未改变原版日文/英文文本编码、模板与颜色；tm0/tm1/tm2
   行宽逻辑（`WIN_LINE_WPX`）与 tm3 中文 12px 逻辑未改。

6 项验收：无新增清屏/重复绘制；无场景文本特判（包装只在游戏侧打印调用点）；
只改问题控制码与三个调用点；保留原渲染调用链；两游戏标准构建 exit 0、回归
场景通过；日文 origin 同位置仍由原版路径显示（未改原版模板字节）。

### 6.5 验收（实测）

- Ruby 标准 `rt full --seed-only` exit 0、`rows_writer errors=0`，产物 SHA256
  `6d34a8a7f43e9b9ed4fd516916d060cde17a522c6704d39d08ac8c1ce7bd676a`；
  `out/game.bin` 27,908B 嵌入产物逐字节一致。
- Sapphire：在端口映射 staging 中重编 `hook/out/game.bin`（27,908B，SHA256
  `cfb21c6524892755515b78192e2afcd18be64c95df318363927ccfd2b92d3e3a`）后标准
  构建 exit 0、`rows_writer errors=0`，产物 SHA256
  `058a199bbbe33d1a89e87f44109270f5bda11d8e4c612bf4c57df3a4a181be34`；
  映射点：三处调用点均 `bl 0x081B5068`，跳板指向 Sapphire `game.bin`
  `0x08802411`，`Menu_PrintText` 目标 `0x0806F170`，嵌入一致。
- bot 采集（两侧 origin/translated `[PROVE] OK`，exit 0）：
  - Ruby `pc_item_storage` `20261220T103043_352446`：127 对帧；
  - Sapphire `pc_item_storage` `20261220T103525_336858`：127 对帧；
  - **Ruby/Sapphire 127/127 帧 0 像素差**；两版说明图
    `images/{POKEMON_RUBY_AXVJ00,POKEMON_SAPP_AXPJ00}/pc_item_storage_20261220.png`
    已用该次采集重新生成（1920×1032，2x NEAREST，4×3 12 格，两图逐字节一致）。
  - Ruby 本次与修复前基线 `20261220T090517_202603` 逐帧对比：127 对帧中
    **58 帧变化，每帧均恰好 503 像素，差异 bbox 全为 `(134,18)-(200,30)`**
    （仅名称列首行）；其余 69 帧 0 像素差（结果框、数量列、菜单、装饰子菜单等均不变）。
  - 关键帧查看：帧 067 `▶PP多项全补剂× 21`、帧 103 `▶PP多项全补剂× 11`
    名称与 `×` 数量列之间有间距、无重叠；帧 041/067/103 说明框文案与之前验收一致；
    帧 023 背包列表、帧 115 装饰子菜单等未受影响。
- 回归（Ruby）：`bag` `20261220T103617_404862` 263 对帧，与基线
  `20261220T091509_340871` 逐帧 0 像素差；`pc_storage` `20261220T103653_260278`
  128 对帧，与基线 `20261220T091553_921984` 逐帧 0 像素差。
- 回归（Sapphire）：`bag` `20261220T103821_042749` 263 对帧，与基线
  `20261220T093013_269809` 逐帧 0 像素差。
- 静态核对：Ruby/Sapphire 跳板旧槽（原 NickSlot2）复用后，`NickSlot_Tramp`
  机器码同为 `00 4b 18 47 51 00 80 08`（目标 `0x08800051`），三处 PC 列表 BL
  反汇编均指向新跳板（Ruby `0x081B50D8` / Sapphire `0x081B5068`）。

### 6.6 边界（未验证）

- 本次 bot 场景只经过普通道具（带数量）名称绘制函数；钥匙物品与招式/秘传学习器
  两支调用点同样已改跳同一包装，但未用新存档单独采集帧验证（两支与普通路径共用
  同一 `FC 14 06` 包装和 tm3 渲染逻辑）。
- `FC 14` 的自定义步进只在 tm3 后端生效；tm0/tm1/tm2 保持原 8px 语义（本次未改动，
  未新增其他场景调用）。
- 未实机验证；未逐帧人工查看全部 127 对帧（关键帧查看 + 全量 Ruby/Sapphire 像素
  diff + 与基线 diff）；未新增/重跑 `battle_dialog` 等历史场景（NickSlot 调用点只把
  同目标跳板改为直连 `NickSlot_Tramp`，机器码逐字节一致）。
