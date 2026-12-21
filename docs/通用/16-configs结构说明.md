# 16 — configs 结构说明

> 合并自 `../归档/通用/16-configs简化方案-20261219.md` 与 `../归档/通用/17-游戏配置结构说明-20261219.md`（2026-12-22）。
> 本页只保留当前有效配置结构、字段约束与关键变更摘要；前期体积盘点、已废弃的 `_shared` 方案测算与逐轮回归流水均归档于上述两篇原件。

---

## 1. 设计原则

1. **一个游戏一个自包含目录** `configs/<gameId>/`：包含该游戏汉化所需的全部配置与资产，不设跨游戏 `_shared` 回退。
2. **一个游戏只有一个主配置文件** `game.json`：身份、ROM 布局、提取/注入策略、字符表参数、字库槽位集中在此。
3. **大块数据单独成文件**：`translate/texts.json`（原文语料 + 模块定义）与 `translate/texts_translated.json`（译文缓存）。
4. **目录/文件名直白**：`charmap.txt`、`fonts/`、`translate/`、`tiles/`、`hook/`。
5. **说明文档统一放 `docs/`**，配置目录内不再保留零散说明 README。

---

## 2. 目录结构

```
configs/<gameId>/
  game.json              # 唯一主配置文件
  charmap.txt            # PCS 字符编码表（encode + armips loadtable）
  fonts/                 # 字库 BDF（运行时引用）
  translate/
    texts.json           # 原文语料 + 模块定义
    texts_translated.json# 译文缓存
    lexicon/             # 词表（构建时覆盖缓存）
  tiles/                 # 图形资产 PNG + meta/（+ Ruby 的 prerendered.json）
  hook/                  # 渲染补丁（独立完整源码包 + build.bat + out/game.bin）
```

当前两套配置实况：

| 目录 | Ruby `POKEMON_RUBY_AXVJ00` | Sapphire `POKEMON_SAPP_AXPJ00` |
|---|---|---|
| `game.json` | 有 | 有 |
| `charmap.txt` | 有（69,799 B） | 有（69,799 B，同 Ruby） |
| `fonts/` | 5 个运行时 BDF | 5 个运行时 BDF（同 Ruby） |
| `translate/` | `texts.json`、`texts_translated.json`、`lexicon/`（11 个 json） | 同左 |
| `tiles/` | PNG + `meta/` + `prerendered.json` | PNG + `meta/` |
| `hook/` | 完整源码 + `out/game.bin` | 独立完整包（由 Ruby 一次性物化并独立维护） |

`fonts/` 运行时引用的 5 个 BDF：`normal.bdf`、`middle.bdf`、`small.bdf`、`normal.base.shadow.bdf`、`small.base.shadow.bdf`。
离线参考 BDF（`normal.base.bdf`、`small.base.bdf`、`small_us_cn*.bdf` 共 5 个）放在 `scripts/font/reference/`。

---

## 3. game.json 分区

| 分区 | 字段 | 含义 | 读取处 |
|---|---|---|---|
| 顶层 | `game_id`、`label` | 游戏 id 与显示名 | `config_loader.load_game_identity` |
| `layout` | `expands_rom`、`expansion_start`、`font_boundary`、`table_area`、`table_area_end` | ROM 扩容与内存/表区布局 | `load_game_config`、`layout.py`、`patch_table.py`、`rom_writer.py`、`engine.py` |
| `extraction` | `script_bank_min`、`script_text_ptr_opcodes`、`encoding`、`trusted_lz_bands`、`reject.gfx_string_target`、`allow.设置菜单` | 文本提取/注入地址带与编码 | `policy.py`、`codec.py`、`extract.py` |
| `translate` | `placeholders`、`rejects`、`reject`（`title_gfx_sites`、`pointer_target`）、`allow`（`birch_early_pool`、`trainer_ui`） | 翻译与注入策略 | `load_policy`、`policy.py`、`intro_addrs.py`、`translate_plan.py` |
| `charmap` | `escape`、`ideospace_bytes`、`chinese_leads` | PCS 字符表参数 | `load_codec` → `charmap.py` |
| `fonts` | `embed_primary`、`font_slots[]` | 字库槽位（Normal/Middle/Small） | `load_font_config`、`engine.py`、`font_patch.py` |

`font_slots[]` 每项字段：`label`、`addr`、`glyph_count`、`bytes_per_glyph`、`bdf`、`ink`、`pad_top`、`shadow`、`shadow_bdf`、`absolute`、`advance`、`slot_size`、`slot_chars`。

---

## 4. 各目录职责与维护约束

| 路径 | 职责与约束 |
|---|---|
| `charmap.txt` | PCS 编码/解码与 armips `loadtable` 共用字符表 |
| `fonts/` | 字库 BDF；`fonts.font_slots[].shadow` **必须为 `false`**（由渲染层 `grid_draw_chs` 程序化补右下 1px 阴影，避免双重阴影糊字） |
| `fonts`（Small 约束） | `ink` 9x10 / `advance` 10 必须与 hook `CHS_INK_SMALL_W=9` / `CHS_GLYPH_ADVANCE_SMALL=10` 一致；`pad_top`：Normal 2、Small 6 |
| `translate/texts.json` | 原文语料 `entries` + `modules`（范围/写入方式/`word_count`）。`entries` 中少量历史遗留非空 `translated` 字段会被 `_harvest_into_cache` 纳入缓存 |
| `translate/texts_translated.json` | 译文缓存（`{status, original, translated}` 数组） |
| `translate/lexicon/` | 词表 json（构建时优先于缓存）。改译文时 `texts_translated.json`、`lexicon/` 与 `texts.json` 中同名条目需保持一致 |
| `tiles/` | tiles 阶段导入的 PNG 与 `meta/*_meta.json`（含 `indexed_png` 索引色导入模式）；Ruby 另存 `prerendered.json` |
| `hook/` | armips 补丁与 C 钩子；改 C 后必须先跑本游戏 `hook/build.bat` 更新 `out/game.bin`，再跑 `rt full` |

- `translate.rejects`：Ruby 9 条；Sapphire 已清空为 `[]`。
- `translate.reject.pointer_target.addr_bands`：代码只取 `addr_bands[0]`；「设置菜单」地址段只保留 `extraction.allow.设置菜单.addr_bands`。
- 历史归档：`translate/dropped.json` 已移至 `../归档/configs-dropped/<GAME>_dropped.json`；`lexicon/wiki.py` 已移至 `scripts/textdata/lexicon_wiki.py`；`src/util/configs/POKEMON_*` 已标 DEPRECATED（仅保留给离线工具）。

---

## 5. 与旧版散装配置对照

| 原位置 | 现位置 |
|---|---|
| `translate/config.json` | `game.json → translate` |
| `translate/font.config.json` | `game.json → charmap` + `game.json → fonts` |
| `hook/config.json` | `game.json → layout` |
| `translate/prerendered.json` | `tiles/prerendered.json` |
| `translate/README.md` | 本文档 |
| `configs/_shared/{fonts,charmap.txt,lexicon}` | 已取消，回填至各游戏目录自包含 |

---

## 6. 关键结构变更摘要（2026-12-19 ~ 12-21）

1. **死配置与未引用文件清理**：清空 Sapphire 无效 `rejects`，移除 `rt.toml` 无消费者段、`escape_bytes`、`_fonts_dir`、`hook/gen/`、`hook/Makefile`、`hook/patches/font.origin.s`、`ui_pss.asm`、`tiles.config.json` 与未编源码；`pokeruby_jp.sym`（4.18 MB）已移除，已验证符号迁入 `../归档/ruby-reports/109-符号表移除与已验证地址-20261219.md`。
2. **hook 独立完整包（2026-12-21）**：取消构建期跨游戏派生，Sapphire `hook/` 物化为独立完整源码与 `out/game.bin`，手动同步方法见 `configs/POKEMON_SAPP_AXPJ00/hook/README.md`。
3. **标点恢复日版字形（2026-12-19）**：移除独立 `Sym` 标点小库（`font_slots` 仅余 Normal/Middle/Small）；`。！？：…ー・「」『』/` 走日版原版 PCS 单字节（`AD/AB/AC/F0/B0/AE/AF/B3/B4/B1/B2/BA`），`，、；` 走 CHS Normal F7 槽（`1E5E/1E63/1E9B`，由 `patch_font_punct.py` 补字形）。
4. **16MB 表区迁移与溢出预检（2026-12-19）**：两游戏 `game.json → layout` 统一配 `table_area: 0x00EC8000`、`table_area_end: 0x00F00000`；`src/rt/rows_writer.py` 写入前做只读边界预检，防止正文扩展区覆盖表区。
