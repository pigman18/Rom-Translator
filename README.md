# 目标

宝可梦 G3 日版全汉化。

## RT 快速用法

```bash
# 命令行（从仓库根，src 布局需 PYTHONPATH=src）
python -m rt --help
python -m rt full "roms\origin\POKEMON_RUBY_AXVJ00.gba" --seed-only --target zh-Hans -o "roms\outputs"

# 桌面面板（pywebview；需要 pip install pywebview）
python -m rt panel
```

架构与面板协议见 `docs/通用/15-RT架构与面板协议.md`。
