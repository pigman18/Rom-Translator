# tiles 导出粒度、OAM 规格与「日版导出 → CN 导出 → 复制 PNG」流程（2026-12-10 实测）

> 本文合并原 `77-tiles零散图判定与32x16重导出规格.md` 与 `78-tiles导出粒度与日版-CN复制流程.md`（原 `77` 已迁入 `../归档/ruby-reports/`），只保留当前有效的 OAM 规格、工具用法与避坑规范。

---

## 1. 核心结论：零散地址均为 OAM 精灵

`configs/POKEMON_RUBY_AXVJ00/tiles` 里除标题图（compose）外，以下零散地址全部是 **OAM 精灵**，不是 BG。此前被拆成 192/96/48 张 8×8，仅因导出未填 `sprite_size` / `sprite_layout`。

OAM 真实尺寸 = `shape`（**ATTR0** bit14-15）+ `size`（**ATTR1** bit14-15）查表（注意：`shape` 在 ATTR0，`size` 在 ATTR1，不要从 `a1/a2` 混读）。

---

## 2. 工具改动：sprite_layout（混排尺寸 + 可见标签拼接）

当同一 tileset 被不同尺寸 OAM 共用（如 64×32 + 32×32），或一条可见标签由多个相邻 OAM 横向并排（dx=32）拼成时，使用 `sprite_layout`（优先于 `sprite_size` + `count`）：

```yaml
sprite_layout:
  # 20 个 32x16 OAM = 5 条 × 4 个，每 4 个拼成一条 128x16
  - {tile_offset: 0,  tile_w: 4, tile_h: 2, count: 12, bank: 0, merge_group: 4}
  - {tile_offset: 96, tile_w: 4, tile_h: 2, count: 8,  bank: 1, merge_group: 4}
```

- `merge: true`：不同尺寸相邻拼接（64×32 + 32×32 → 96×32）。
- `merge_group: N`：同尺寸重复横向拼接（N 个 32×16 → 128×16）。
- **禁止**把 4 个 32×16 直接写成 `tile_w: 16, tile_h: 2`：GBA sprite 内部按 sprite 顺序行优先排列，宽读会直接拼成花屏。

---

## 3. 标准流程：两边各自 export，复制 PNG

**不手拼图、不猜 bank**：尺寸与 bank 全部来自实测的 preset 配置。

1. 在日版配置与 CN 配置分别登记同名 preset（各自地址/palette/pointers）。
2. 两边各自运行 `tiles_patcher.py export`。
3. **将 CN 导出的 PNG 复制到日版 `tiles/` 目录**（文件名换成日版地址前缀），**保留日版导出生成的 meta**。
4. 走标准 `python -m rt full "roms\origin\POKEMON_RUBY_AXVJ00.gba" --seed-only --target zh-Hans -o "roms/outputs"` 在 tiles 阶段自动导入（调色板前提：CN 与日版对应 palette 除 index0 透明色外逐字节相同）。

---

## 4. 实测地址、OAM 规格与调色板映射

| 日版地址 | 内容 | OAM 组成 → 导出图 | 日版 palette（调色板注意） | CN 地址 | CN palette |
|---|---|---|---|---|---|
| `0x083B9C3C` | 查找筛选列表彩色条带 | 24 × 32×16 → 6 × 128×16 | `0x083B9BFC` bank0/1（OAM pal=3→bank0, pal=7→bank1） | `0x086B29E0` | `0x08E8B1C4` |
| `0x083B9434` | ポケナビ子界面标题条 | 20 × 32×16 → 5 × 128×16 | `0x083B93F4` bank0/1 | `0x086B5B50` | `0x08E88A28` |
| `0x083B9920` | ポケナビ系统菜单条带 | 12 × 32×16 → 3 × 128×16 | `0x083B9900` bank0（前 3 块为高亮） | `0x086B6FD0` | `0x08E89958` |
| `0x083BA91C` | ポケモンサーチ/てもち 等 | 8 × 32×16 → 4 × 64×16 | `0x083BA168` bank0 | `0x086B24A0` | `0x08E88A68` |
| `0x083BAC04` | 查找结果页标签 | 6 × 32×16 → 3 × 64×16 | `0x083BA188` 首 32B（tile 0-31 属 ribbon、32-47 属 search_list） | `0x086B27A0` | `0x08E8ACE4` |
| `0x083BA1A8` | 主菜单标题「菜单」 | 64×32 + 32×32 → 96×32 | `0x083BA168` bank0 | `0x08E88358` | `0x08E88A68` |
| `0x083BA2DC` | 状态子界面标题 | 64×32 + 32×32 → 96×32 | `0x083BA168` bank0 | `0x08E89978` | `0x08E88A68` |
| `0x083BA408` | 纪念奖章标题 | 64×32 + 32×32 → 96×32 | `0x083BA168` bank0 | `0x086B2F40`（**勿用英文 `0x08E8B3A0`**） | `0x08E88A68` |
| `0x083BA578` | 训练家之眼子界面标题 | 64×32 + 32×32 → 96×32 | `0x083BA188` bank0（非 bank1） | `0x086B3100` | `0x08E8ACE4` |
| `0x083BA6A8` | 地图顶部标签条 | 2 × 64×32 | `0x083BA168` bank0 | `0x086B4E70` | `0x08E88A68` |

> 说明：`0x087EE9C8`（摘要招式列表属性图标，23×32×16，pal `0x087EF450`）与 `0x083BAC04`（查找结果页标签）文字相同但属两块不同数据。

---

## 5. 常用排查命令与避坑教训

```powershell
# 判定某个 tileset 是什么、尺寸与真实调色板
python scripts/tilemap/classify_tilesets.py --run <run_dir>/origin --frame 148 [--addr 0x083B9C3C]
```

- **OAM pal 号 ≠ ROM bank 下标**，也不能手填 `bank_list` 或靠 PNG hash 跳过写入。
- **选中高亮行不可直接当普通 sprite 逐像素比对**：`0x083B9C3C`、`0x083B9920` 首行受 `BLDCNT` 亮度提亮，应比对未选中行或同选中状态对照。
- **同一 UI 在 CN ROM 可能有英文原版与汉化组中文两个副本**（如 `0x08E8B3A0` vs `0x086B2F40`），选源前先解码核对。
- **LZ77 重压缩字节与原版不同属正常**，验收看解压像素与 bot 逐帧画面。
- **历史事故教训**详见 `../归档/ruby-reports/80-tiles重导出心得教训.md`。
