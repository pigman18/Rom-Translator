# translate/ — 翻译阶段配置（POKEMON_SAPP_AXPJ00 蓝宝石日版）

本作配置由 `POKEMON_RUBY_AXVJ00` 移植：

- `texts.json`：`src/util/configs/POKEMON_SAPP_AXPJ00.yaml` 从日版蓝宝石导出的 28 个模块语料；
  模块归属按 Ruby 同地址映射校正，`dropped.json` 保存清理掉的未翻译垃圾/重复片段条目。
- `texts_translated.json`：翻译缓存；沿用 Ruby 同原文缓存，另补入 202 条蓝宝石独有图鉴说明
  与 4 条剧情译文（2026-12-18）。
- `lexicon/`：与 Ruby 共用的词库（属性/招式/道具/地点等）。
- `config.json`：占位串/拒绝与放行地址带（地址已按 Ruby→蓝宝石锚点映射）。
- `font.config.json`：字库槽位与 16MB 布局固定地址（与 Ruby 相同）。
