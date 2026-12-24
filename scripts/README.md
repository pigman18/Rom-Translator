# scripts/ 索引

规则：**一个目录 = 一个小功能**，目录名说清"这脚本干什么"，不按"分析/工具"这类大词划分。
主流程（构建、打包、场景运行）只读这里，不在目录里做数据加工。

| 目录 | 做什么 | 常用入口 |
|---|---|---|
| `build/` | 静态守门 | `evidence_gate.py --status/--check`（取证记录，`hook/build.bat` 已不再调用）；`lint_lua.py`（bot 改完先跑） |
| `font/` | 中文字库生成、预览、修补 | `gen_chs_bdfs.py`（BDF，读取 `game.json → fonts`）；`build_chinese_font.py`（出 C 数组/头文件）；`bdf_preview.py`、`test_glyph_18.py`、`glyph_valign.py`、`bdf_fill_missing.py`、`patch_font_punct.py` |
| `verify/` | 符号/地址校验（**不做成品 ROM 静态验收**） | `verify_pokeruby_jp_sym.py`、`verify_jp_addrs.py` |
| `textdata/` | 抽取→翻译→注入链的辅助 | `run_batch.py`、`run_verify_batch.py`、`build_baseline.py`、`show_baseline.py`、`coverage_report.py`、`merge_extract_cfg.py`、`fix_ptr_*.py`、`apply_text_cleanup.py`、`full_ref_index.py` |
| `tables/` | 表几何 / stride / 汇编数据生成 | `gen_item_stride.py`（`src/rt/item_table_plan.py` 引用）、`stride_v4_verify.py`、`a2_final_plan.py`、`emit_contest_moves_stride32.py` |
| `maps/` | 地图 ID、NPC、场景坐标 | `map_ids_full.py`、`map_ids.py`、`list_all_city_maps.py`、`list_interactables.py`、`list_objects.py`、`calibrate_all.py` |
| `scene/` | 场景注册、生成与合图/联系表 | `gen_scenes.py`、`scene_gate.py`、`calibrate_scenes.py`；**自检/验收合图必用** `build_frame_contact_sheet.py`（全帧或 `--start/--end` 区间联系表）；场景专用说明图 `build_*_sheet.py`（见下节） |
| `scene_assets/` | 场景图形采集与资产回推 | `harvest_obj_assets.py`（`ui_sweep.lua` 引用）、`harvest_all_scene_assets.py`、`capture_scene_graphics.py`、`emit_scene_presets.py`、`infer_preset_palette.py` |
| `window/` | TextPrinter 窗口、排版宽度 | `dump_wins.py`、`scan_wins.py`、`probe_wins.py`、`strict_census.py`、`find_text_rows.py`、`dump_font_slots.py` |
| `tilemap/` | 图块与 BG tilemap 比对 | `render_bg_layer.py`（按帧分离渲染 BG0..BG3，图层级取证）；`window/cmp_tilemap.py`、`tilemap_scan.py`、`find_tile.py`、`charblock_map.py`、`audit_tiles_vs_screen.py` |
| `image/` | 截图裁切与差异图 | `png_diff.py`、`crop_png.py`、`pixel_ascii.py`、`region_ascii.py` |
| `memory/` | RAM / 存档 / 结构布局诊断 | `probe_sav_state.py`、`diff_sav_full.py`、`derive_template_layout.py`、`dump_objects.py`、`find_party_hp.py` |
| `gdb/` | GDB 探针、调用链、反汇编 | `find_callers.py`（`src/rt/struct_trampoline.py` 引用）、`step_trace.py`、`trace_callpath.py`、`gdb_loop.py`、`emu_run.py`、`disasm_thumb.py` |
| `battle/` | 战斗 / 野生表 | `scan_wild_headers.py`、`parse_wild_headers.py`、`plan_rng_sweep.py` |
| `pokedex/` | 图鉴条目与指针 | `dump_pokedex_entry.py`、`check_dex_overlap.py` |
| `warp/` | 传送/瞬移存档工具 | `warp_tool.py`（`bot.lua` 注释引用）、`set_teleport_move.py`、`explain_warp_limit.py` |
| `firered/` | 火红参照实验（GDB 探针） | `310_nick_slot_gdb.py`、`311_party_ewram.py` |

## 场景合图 / 联系表脚本（`scene/`）

> 规则：自检/验收合图必须用这里已有的脚本，**禁止临时手写拼图/按 shot 名挑帧**；
> 默认原尺寸（`--scale 1`）或整数倍 NEAREST，不缩放；动工前先看 `docs/通用/事故记录.md`。

| 脚本 | 用途 |
|---|---|
| `build_frame_contact_sheet.py` | 通用联系表：一次 run 的全部或 `--start/--end` 区间帧；`--side origin|translated --cols --scale`，默认 scale=1 |
| `build_all_scene_images.py` | 生成 `images/{gameId}/{sceneId}.png` 说明图：来源固定 `jp`/`jp-zh` 两列，调用 `build_multisource_sheet.py`，每次覆盖同名文件 |
| `build_effect_sheets.py` | 全场景翻译效果图（去重 review + 交付） |
| `build_intro_story_4ver_sheet.py` | 开场剧情四版本对比（日 / 我方 / 美版汉化 / 第三方汉化） |
| `build_intro_story_pair_sheet.py` | 开场剧情到卡车 origin/translated 对照说明图 |
| `build_safari_zone_sheet.py` | 狩猎地带场景关键状态说明图（按 manifest 标签取帧，含付费扣 500 后金额帧） |
| `build_shop_sheet.py` | 商店购买流程关键状态说明图（列表/数量/确认/扣款后钱包/返回/退出） |
| `build_master_ball_catch_pc_sheet.py` | 大师球捕获送电脑场景关键状态说明图（origin/translated 2x NEAREST） |
| `build_master_ball_catch_pc_4ver_sheet.py` | 大师球捕获送电脑场景四版本文本提示对比图（日/我方/美版/第三方，裁文本框 2x NEAREST） |
| `build_master_ball_bag_close_sheet.py` | 战斗/普通背包「关闭背包」说明四版本对照图（日/我方 Ruby/美版汉化/我方 Sapphire，支持 `--ruby-frame/--us-frame/--sapp-frame`，整帧 2x NEAREST） |
| `build_pokeRS_merged_sheet.py` | 合并后 `all_save_sweep`/`overworld_sweep`/`ui_sweep`/`newgame_sweep` 关键状态 origin/translated 双列说明图（2x NEAREST） |
| `build_battle_already_out_sheet.py` | battle_already_out 场景说明图（历史采集专用） |
| `build_contest_multichoice_sheet.py` | contest_multichoice 场景说明图 |
| `build_dex_search_sheet.py` | dex_search 场景说明图（历史采集专用） |
| `build_naming_keyboard_sheet.py` | naming_keyboard 场景说明图（历史采集专用） |
| `build_trainer_card_back_sheet.py` | trainer_card 场景说明图 |
| `build_trainer_eye_sheet.py` | 训练家之眼全列表场景说明图（历史采集专用） |
| `build_ruby_fixed_table_sheet.py` | 固定表译文同步验收说明图 |
| `build_ruby_story_pilot_sheet.py` | 剧情文本同步试点说明图 |
| `build_ruby_story_sync_sheet.py` | 剧情文本全量同步说明图 |
| `build_sapphire_sheets.py` | 蓝宝石各场景说明图 |
| `build_sapphire_story_sync_sheet.py` | 蓝宝石剧情文本全量同步说明图 |

## 不能随意改路径的引用

- `configs/<game>/game.json` 的 `fonts` 段 → `scripts/font/gen_chs_bdfs.py`
- `src/rt/item_table_plan.py` → `scripts/tables/gen_item_stride.py`
- `src/rt/struct_trampoline.py` → `scripts/gdb/find_callers.py`

移动这些脚本必须同步改上面三处，否则构建/导入直接断。
（`configs/<game>/hook/build.bat` 已于 2026-11-23 解除对 `evidence_gate.py` 的调用。）

## 已删除的调研脚本

2026-11-23 清掉 561 个一次性调研/诊断脚本（`research/firered` 300+、`research/ruby` 180+、`diag/` 40+ 等），
结论已并入 `docs/POKEMON_RUBY_AXVJ00/`（历史备份未保留，可从 Git 历史追溯）。
