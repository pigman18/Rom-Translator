# src/util/configs/（离线工具旧配置，DEPRECATED）

本目录是 `src/util/*` 离线工具（`texts_patcher.py`、`gdb_patcher.py` 等）与 `scripts/` 历史脚本使用的配置，**不是** `python -m rt` 流水线的输入。

- 流水线构建的唯一真源：`configs/<gameId>/`（`game.json`、`translate/*`、`tiles/`、`hook/`）。
- 本目录的 `POKEMON_*` yaml/json 保留供离线工具与地址对照使用；新改动请写 `configs/<gameId>/`。
- `POKEMON_EMERALD_*`、`POKEMON_FIRE_*`、`POKEMON_LEAF_*`、`宝可梦红宝石美版汉化.yaml`、`POKEMON_RUBY_AXVE.yaml` 为参照/其他版本配置。
