# POKEMON_SAPP_AXPJ00 hook/ — 独立完整 hook 包

本目录是 Sapphire 的完整独立 hook 包，由当前 Ruby hook 经
`scripts/port/rs_hook_port.py --copy` 一次性重映射生成并补入本游戏专属文件，
之后独立维护；`rt full` 不会在构建时做跨游戏复制或地址重映射。

## 对外契约

- `build.bat`：本游戏 hook 的唯一编译入口，负责编译 `src/` → `out/game.bin`、
  `out/game_syms.asm`；
- `out/game.bin`：主流程只消费并校验该预编译产物（流水线不自动编译 C）。
  `out/game.map`、`*.elf`、`*.o` 为构建中间产物，不入库。

`main.asm`、`patches/`、`include/`、`game_addrs.asm`、`assets/`、`src/` 等均为
本目录内部文件，供本游戏 `build.bat` 与 armips 使用；主流程仅把本游戏 `hook/`
目录整体 staging 到 `work/<game>/build/`。

本游戏专属文件（当前）：

| 文件 | 说明 |
|---|---|
| `out/game.bin`、`out/game_syms.asm` | 预编 C 钩子与导出符号 |
| `patches/party_fieldmove_names.asm` | 重定位后的招式名表地址（`0x08EC8AF4` 系列） |
| `src/bag/hooks_origin.s` | 手写跳转字（`.dh 0xF175, 0xFA28`） |

## 与 Ruby hook 同步（开发手动操作，不属于 rt 流水线）

Ruby hook 更新后，Sapphire 不会被自动带着变化；需要同步时才手动执行：

1. 保留本目录 Sapphire 专属文件（上表 4 个文件 + 本 README）；
2. 运行 `python scripts/port/rs_hook_port.py --copy --src configs/POKEMON_RUBY_AXVJ00/hook --dst configs/POKEMON_SAPP_AXPJ00/hook`，确认输出 `miss=0`；
3. 覆盖回第 1 步保留的 Sapphire 专属文件；
4. 在本目录运行 `build.bat` 重新生成 `out/game.bin`、`out/game_syms.asm`；
5. 按标准流水线构建并验收后再提交。
