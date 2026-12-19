# POKEMON_SAPP_AXPJ00 hook/ — 派生覆盖包

本目录不保存 Sapphire 的 hook 源码。构建时由 `src/rt/font_patch.py` 的
`_stage_hook_tree()` 在 `work/<game>/build/` 生成 staging：

1. 复制母版 `configs/POKEMON_RUBY_AXVJ00/hook/`（唯一源码）；
2. 运行 `scripts/port/rs_hook_port.py` 做 Ruby→Sapphire 地址重映射；
3. 用本目录覆盖生成树；母版 `out/` 不进入 Sapphire staging。

本目录只保留 Sapphire 专属文件（16MB 布局参数在 `game.json → layout`）：

| 文件 | 说明 |
|---|---|
| `out/game.bin`、`out/game_syms.asm` | 预编 C 钩子；流水线只嵌入现有 `game.bin`，不自动编译 C（`game.map` 为构建中间产物，不入库） |
| `patches/party_fieldmove_names.asm` | 重定位后的招式名表地址（`0x08EC8AF4` 系列） |
| `src/bag/hooks_origin.s` | 手写跳转字（`.dh 0xF175, 0xFA28`） |

改 C / asm 钩子：改 `configs/POKEMON_RUBY_AXVJ00/hook/` 母版；Sapphire 的
`out/game.bin` 需按原流程重新编译后放回本目录（与当前源码对应的预编产物）。
