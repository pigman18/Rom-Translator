# 02 — PC 道具存储场景与电脑道具文案同步（2026-12-20）

> 本文只记录已在 Sapphire 当前产物上实测验收的内容。同步来源为 Ruby
> `docs/POKEMON_RUBY_AXVJ00/116-pc_item_storage场景与道具存储文案修复-20261220.md`
> 的根因修复（gStringVar1/2/3 扩容 + tm0/tm1/tm2 行像素游标）与场景/存档。

## 1. 同步内容

- 场景脚本：`bot/scenes/POKEMON_SAPP_AXPJ00/pc_item_storage.lua`
  （复制自 Ruby 同场景，复用通用 `_lib.lua`）。
- 默认存档：`bot/scenes/POKEMON_SAPP_AXPJ00/saves/pc_item_storage.sav`
  （复制自 Ruby `pc_item_storage.sav`，自家 2F `(4,2)`、`map=1:1`）；
  `saves/scene_saves.json` 已登记 `pc_item_storage → pc_item_storage.sav`。
- Hook 侧：Sapphire 为 Ruby hook 的构建期派生包，本轮已随母版包含
  - `hook/patches/stringvar_buffers_reloc.asm` 的 403 处地址重指
    （gStringVar1/2/3 → `0x0203F800/0x0203F900/0x0203FA00`，各 256B）；
  - `PrintNextChar_hook.c` 的 `WIN_LINE_WPX=0x1E` 行像素游标（tm0/tm1/tm2）；
  - `SummaryScreen_PrintTrainerMemo_hook.c` 新 gStringVar1 地址。
  Sapphire 侧在端口映射 staging 重编了 `hook/out/game.bin`（27,668B），
  重建产物 SHA256 `5767b6f0ac4b8ba92f39e6cf950b3413e99118b4c517e4bb5145a5a8fda5ba28`。
- 文案：两游戏 `translate/texts_translated.json` 中电脑道具存储相关 7 条键
  （寄存/取走/丢弃结果、丢弃确认、三条数量询问）译文逐条核对一致；
  构建 `rows_writer errors=0`。

## 2. 场景与运行

```powershell
python bot/run.py POKEMON_SAPP_AXPJ00 pc_item_storage
```

流程与 Ruby 场景相同：读档落在自家 2F `(4,2)` → 电脑前按 A → 开机文本 →
主菜单四项 → 道具存储子菜单四项 → 背包列表（`DISPCNT=0x1740` 硬闸门）选第 6 项
「PP多项全补剂」→ 寄存 21 个 / 取走 10 个 / 丢弃 11 个确认与结果 → 装饰子菜单
四项 → 关闭电脑回房间。

说明图：`images/POKEMON_SAPP_AXPJ00/pc_item_storage_20261220.png`
（2x NEAREST，4×3 共 12 格：起始/开机文本/主菜单/取走子菜单/背包菜单/
数量询问 ×21/寄存结果/取走结果/丢弃确认/丢弃结果/装饰子菜单/关机后房间）。

## 3. 验收（实测）

- 采集：`pc_item_storage/20261220T094121_346813`，127 对帧；origin/translated
  两侧 `[PROVE] OK`，exit 0；translated manifest SHA =
  `5767b6f0ac4b8ba92f39e6cf950b3413e99118b4c517e4bb5145a5a8fda5ba28`。
- 与 Ruby 修复版同场景采集（`20261220T090517_202603`，127 对帧）逐帧像素对比：
  **127/127 帧 0 像素差**；两版说明图（`images/POKEMON_RUBY_AXVJ00/pc_item_storage_20261220.png` 与
  `images/POKEMON_SAPP_AXPJ00/pc_item_storage_20261220.png`）逐像素一致。
- Sapphire 关键帧 041/067/094/103 说明框：
  `存放了21个 / PP多项全补剂。`、`取走了10个 / PP多项全补剂。`、
  `确定丢掉11个 / PP多项全补剂吗？`、`丢掉了11个 / PP多项全补剂。`；
  帧 RAM 新缓冲 `0x0203F800` 含完整 `PP多项全补剂`，`0x0203F900` 含数量。
- 另跑 Sapphire `bag` 场景 263 对帧（`20261220T093013_269809`）exit 0，
  与修改前基线逐帧 0 像素差。

## 4. 边界（未验证）

- 未实机验证；Sapphire 仅跑了 `pc_item_storage` 与 `bag` 两个场景，其余场景未逐项重跑。
- 未在 Sapphire 单独复跑数量 3 的单数探针；Sapphire 与 Ruby 同帧像素完全一致，
  单数路径在 Ruby 侧已用数量 3/1 临时探针验证（探针已删除）。
- 未逐帧人工查看全部 127 对帧（采用与 Ruby 版 127 对帧全量像素 diff+关键帧核对）。
