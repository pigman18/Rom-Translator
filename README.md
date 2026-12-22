# Rom-Translator

宝可梦 GBA 日版全汉化工程：提取原文 → 翻译/缓存 → 重排写入 → 字体/hook/tiles 注入，并用 bot 逐帧像素验收。

当前已收录游戏：

- [宝可梦 红宝石 日版（POKEMON_RUBY_AXVJ00）](#宝可梦-红宝石日版pokemon_ruby_axvj00)
- [宝可梦 蓝宝石 日版（POKEMON_SAPP_AXPJ00）](#宝可梦-蓝宝石日版pokemon_sapp_axpj00)

## RT 快速用法

```bash
# 命令行（从仓库根，src 布局需 PYTHONPATH=src）
python -m rt --help
python -m rt full "roms\origin\POKEMON_RUBY_AXVJ00.gba" --seed-only --target zh-Hans -o "roms\outputs"

# 桌面面板（pywebview；需要 pip install pywebview）
python -m rt panel
```

- 架构与面板协议：`docs/通用/15-RT架构与面板协议.md`
- 游戏配置：`configs/<gameId>/`（翻译表、字体、hook、tiles）
- 场景说明图：`images/<gameId>/`；验收文档：`docs/<gameId>/`

---

## 发布包

- 本地构建并打包：`python -X utf8 scripts/release/package_release.py --version v2026.12.22`
- 输出在 `dist/release/<version>/`（git 忽略，不提交二进制 ROM）：每游戏一个 zip，内含流水线原始 ROM、`README.txt`、`BUILD-INFO.json`、`SHA256SUMS.txt`，并生成顶层 `SHA256SUMS.txt` 与 `release-manifest.json`。
- 当前版本仅在 bot / mGBA 自动化采集中验证，未在真机、烧录卡上验证；使用前请确认设备支持 16MB ROM 并备份存档。

---

## 宝可梦 红宝石日版（POKEMON_RUBY_AXVJ00）

| 项 | 值 |
| --- | --- |
| 原版 ROM | `roms/origin/POKEMON_RUBY_AXVJ00.gba`（日版红宝石 3.0，8 MB） |
| 汉化产物 | `roms/outputs/POKEMON_RUBY_AXVJ00_translated.gba`（16 MB） |
| 当前 SHA256 | `33588ad362440b6d01fcee085edd099f9a33a98cceeedef5750333ab1ac0ddba` |
| 配置目录 | `configs/POKEMON_RUBY_AXVJ00/` |
| 说明与验收 | `docs/POKEMON_RUBY_AXVJ00/` |
| 效果图库 | `images/POKEMON_RUBY_AXVJ00/` |

### 汉化效果

#### 标题与开始菜单

| 标题画面 | 开始菜单 |
| --- | --- |
| ![标题画面](images/POKEMON_RUBY_AXVJ00/effect_title_menu_20261217.png) | ![开始菜单](images/POKEMON_RUBY_AXVJ00/effect_start_menu_20261217.png) |

#### 对话与初始宝可梦

| 剧情对话 | 初始宝可梦选择 |
| --- | --- |
| ![剧情对话](images/POKEMON_RUBY_AXVJ00/effect_dialogue_20261217.png) | ![初始宝可梦选择](images/POKEMON_RUBY_AXVJ00/starter_choose_20261217.png) |

#### 背包、宝可梦菜单与摘要

| 背包口袋 | 宝可梦菜单 / 摘要 |
| --- | --- |
| ![背包口袋](images/POKEMON_RUBY_AXVJ00/effect_bag_pockets_20261217.png) | ![宝可梦菜单与摘要](images/POKEMON_RUBY_AXVJ00/effect_pokemon_menu_20261217.png) |

![摘要招式详情](images/POKEMON_RUBY_AXVJ00/effect_bug42_summary_move_detail_20261217.png)

#### 图鉴

| 图鉴列表 | 分布地图 |
| --- | --- |
| ![图鉴列表](images/POKEMON_RUBY_AXVJ00/effect_dex_20261217.png) | ![分布地图](images/POKEMON_RUBY_AXVJ00/effect_dex_area_20261217.png) |

#### 训练家卡与存档

| 训练家卡 | 存档确认 |
| --- | --- |
| ![训练家卡](images/POKEMON_RUBY_AXVJ00/effect_trainer_card_20261217.png) | ![存档确认](images/POKEMON_RUBY_AXVJ00/effect_save_20261217.png) |

#### 宝可梦导航器与训练家之眼

![宝可梦导航器](images/POKEMON_RUBY_AXVJ00/effect_navigator_20261217.png)

![训练家之眼全列表](images/POKEMON_RUBY_AXVJ00/trainer_eye_all_20261221.png)

![查找详情与标记确认弹窗](images/POKEMON_RUBY_AXVJ00/nav_search_menu_20261218.png)

#### 华丽大赛

| 华丽大赛流程 | 摘要华丽大赛招式 |
| --- | --- |
| ![华丽大赛流程](images/POKEMON_RUBY_AXVJ00/contest_play_scene_20261215.png) | ![摘要华丽大赛招式](images/POKEMON_RUBY_AXVJ00/summary_contest_moves_20261218.png) |

#### 战斗与招式学习

| 战斗训练家名 | 秘传技学习 |
| --- | --- |
| ![战斗训练家名](images/POKEMON_RUBY_AXVJ00/battle_trainer_names_20261216.png) | ![秘传技学习](images/POKEMON_RUBY_AXVJ00/effect_learn_hm01_cut_adjust_20261217.png) |

#### PC 盒子与树果搅拌机

| PC 盒子 | 树果标签 |
| --- | --- |
| ![PC 盒子](images/POKEMON_RUBY_AXVJ00/effect_pc_storage_20261217.png) | ![树果标签](images/POKEMON_RUBY_AXVJ00/berry_blender_tags_20261216.png) |

#### 殿堂与联机交换

| 殿堂 | 联机交换 |
| --- | --- |
| ![殿堂](images/POKEMON_RUBY_AXVJ00/hall_of_fame_main_20261216.png) | ![联机交换](images/POKEMON_RUBY_AXVJ00/trade_link_full_20261215.png) |

#### 美版固定表译文同步（2026-12-18）

![美版固定表译文同步](images/POKEMON_RUBY_AXVJ00/fixed_tables_rsc_20261218.png)

#### 剧情文本同步试点（2026-12-18）

![剧情文本同步试点](images/POKEMON_RUBY_AXVJ00/story_pilot_mauville_boy_20261218.png)

#### 剧情文本全量同步（2026-12-19）

![剧情文本全量同步](images/POKEMON_RUBY_AXVJ00/story_sync_school_20261219.png)

#### 构建验收

![16MB 布局验收](images/POKEMON_RUBY_AXVJ00/effect_rom_16mb_20261218.png)

> 更多逐场景修复对照图与验收记录见 `images/POKEMON_RUBY_AXVJ00/` 与 `docs/POKEMON_RUBY_AXVJ00/`。

---

## 宝可梦 蓝宝石 日版（POKEMON_SAPP_AXPJ00）

| 项 | 值 |
| --- | --- |
| 原版 ROM | `roms/origin/POKEMON_SAPP_AXPJ00.gba`（日版蓝宝石，8 MB） |
| 汉化产物 | `roms/outputs/POKEMON_SAPP_AXPJ00_translated.gba`（16 MB） |
| 当前 SHA256 | `1a5e8e2d3eee8568f4f4e7974e24d95366e78c59b6d92364db16a2199473dc46` |
| 配置目录 | `configs/POKEMON_SAPP_AXPJ00/` |
| 说明与验收 | `docs/POKEMON_SAPP_AXPJ00/` |
| 效果图库 | `images/POKEMON_SAPP_AXPJ00/` |

> 标题画面与标题 banner 暂时保留日版；其余配置、字库、文本渲染与 UI 移植自红宝石汉化。

### 汉化效果

#### 新游戏、标题与默认名

![新游戏与默认名](images/POKEMON_SAPP_AXPJ00/newgame_name_male_20261218.png)

#### 开始菜单与设置

| 开始菜单 | 设置界面 |
| --- | --- |
| ![开始菜单](images/POKEMON_SAPP_AXPJ00/start_menu_20261218.png) | ![设置界面](images/POKEMON_SAPP_AXPJ00/options_20261218.png) |

#### 背包

![背包](images/POKEMON_SAPP_AXPJ00/bag_20261218.png)

#### 宝可梦队伍与摘要

![宝可梦队伍与摘要](images/POKEMON_SAPP_AXPJ00/pokemon_menu_20261218.png)

#### 图鉴

![图鉴](images/POKEMON_SAPP_AXPJ00/dex_20261218.png)

#### 导航器与训练家之眼

![导航器与训练家之眼](images/POKEMON_SAPP_AXPJ00/navigator_20261218.png)

#### 存档

![存档](images/POKEMON_SAPP_AXPJ00/save_20261218.png)

#### 剧情文本全量同步（2026-12-19）

![剧情文本全量同步](images/POKEMON_SAPP_AXPJ00/story_sync_mauville_boy_20261219.png)

> 验收范围、场景与边界见 `docs/POKEMON_SAPP_AXPJ00/00-总览.md` 与
> `docs/归档/sapphire-reports/01-剧情文本全量同步-20261219.md`。
