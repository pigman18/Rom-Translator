# Rom-Translator

宝可梦 GBA 日版全汉化工程：提取原文 → 翻译/缓存 → 重排写入 → 字体/hook/tiles 注入，并用 bot 逐帧像素验收。

当前已收录游戏：

- [宝可梦 红宝石 日版（POKEMON_RUBY_AXVJ00）](#宝可梦-红宝石日版pokemon_ruby_axvj00)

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

## 宝可梦 红宝石日版（POKEMON_RUBY_AXVJ00）

| 项 | 值 |
| --- | --- |
| 原版 ROM | `roms/origin/POKEMON_RUBY_AXVJ00.gba`（日版红宝石 3.0，8 MB） |
| 汉化产物 | `roms/outputs/POKEMON_RUBY_AXVJ00_translated.gba`（16 MB） |
| 当前 SHA256 | `6b1ac8d13de618dae2757eab0f6275d7e2c81e6d3c837add7b7cf8882f45a9b4` |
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

![训练家之眼全列表](images/POKEMON_RUBY_AXVJ00/trainer_eye_all_20261217.png)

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

#### 构建验收

![16MB 布局验收](images/POKEMON_RUBY_AXVJ00/effect_rom_16mb_20261218.png)

> 更多逐场景修复对照图与验收记录见 `images/POKEMON_RUBY_AXVJ00/` 与 `docs/POKEMON_RUBY_AXVJ00/`。
