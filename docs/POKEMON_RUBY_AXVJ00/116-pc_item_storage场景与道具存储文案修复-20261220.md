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

### 最新采集（修复后）

| 项 | 值 |
|---|---|
| 采集时间戳 | `20261220T090517_202603` |
| 帧数 | 127 对（origin/translated 两侧 `[PROVE] OK`，exit 0） |
| 产物 ROM SHA256 | `03f9caf6548515df7c9ccaeb7d6275beb70d43c698c62460664db435326b0703` |
| 关键帧 | 001 起始、008 开机文本、009 主菜单、013 取走子菜单、023 寄存列表、032 数量询问 ×21、041 寄存结果、067 取走结果、094 丢弃确认、103 丢弃结果、115 装饰子菜单、127 关机后房间 |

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
