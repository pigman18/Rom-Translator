# START HERE

> 文档按「通用 / 游戏常读 / 归档」三层。**核心必读 10 篇**（本节 + 通用 00/10/11/12/13/14/15/16 + `POKEMON_RUBY_AXVJ00/00-总览.md`）；
> 其余游戏文档按任务选读，`docs/归档/` 非必读、按关键词检索。不要无差别通读全部 docs。

---

## 导航

| 层 | 文档 | 内容 |
|---|---|---|
| 入口 | 本页 | 导航 + 铁律 + 自检 |
| 通用 | `通用/00-工程手册.md` | 铁律、环境与依赖、构建/打包/调试流程、通用坑、文档约定 |
| 通用 | `通用/10-GBA文本渲染原理.md` | 三层结构、原版 vs 汉化模型、12px 占 4 tile、为什么不能换 char block |
| 通用 | `通用/11-BG图层分离检查规范.md` | **显示类问题必读：BG0..BG3 分层渲染、tilemap/tile 取证、GDB 写监视判据** |
| 通用 | `通用/12-固定思维案例.md` | **修显示问题前的分层判据、反面教材与检查清单** |
| 通用 | `通用/13-AI编程架构门禁规范.md` | 改代码前 7 个架构问题、改完 6 项验收 |
| 通用 | `通用/14-UI显示问题定位工作流.md` | 判层→取证→界面层修复→逐帧验收；配套 skill `ui-layout-debug` |
| 通用 | `通用/15-RT架构与面板协议.md` | RT 包目录、`@@` 协议、面板子进程、验收记录 |
| 通用 | `通用/16-configs结构说明.md` | 最终配置结构（每游戏自包含、`game.json` 分区、目录职责）与清理记录 |
| AXVJ | `POKEMON_RUBY_AXVJ00/00-总览.md` | 现状、产物基线 SHA、未修项、文档地图 |
| AXVJ | `POKEMON_RUBY_AXVJ00/10-文本与数据.md` | 协议、注入模型、27 模块表、表算法、物种名、背包 |
| AXVJ | `POKEMON_RUBY_AXVJ00/20-渲染与钩子.md` | textMode 分派、字段、常量、补丁站点、已证伪 |
| AXVJ | `POKEMON_RUBY_AXVJ00/30-问题与验证.md` | 验收铁律、验证纪律、bot 采集流程、回归判据 |
| AXVJ | `POKEMON_RUBY_AXVJ00/40-BUG根因台账.md` | **BUG 根因索引表（每章一行：根因/修法/commit·SHA）；逐章全文见 `归档/ruby-reports/40-BUG根因台账-全文-20261222.md`** |
| AXVJ | `POKEMON_RUBY_AXVJ00/70-改动影响范围与补丁层级.md` | **动手前必读：爆炸半径判定、三次翻车实录、向上找一级的定位法、armips 语法坑** |
| AXVJ | `POKEMON_RUBY_AXVJ00/90-历史与已证伪.md` | 历史阶段、不再维护的概念、踩坑 |
| AXVJ | `POKEMON_RUBY_AXVJ00/场景清单.md` | bot 场景脚本、默认存档、运行命令、关键帧/覆盖范围、说明图、适用前提 |
| Sapphire | `POKEMON_SAPP_AXPJ00/00-总览.md` | Sapphire 现状 |
| Sapphire | `POKEMON_SAPP_AXPJ00/场景清单.md` | Sapphire 场景清单 |
| 火红 | `FIRERED_BPRE00/00-12px与昵称参照.md` | 12px 实测、昵称槽解耦、不要照抄的部分 |
| 归档 | `归档/`（`ruby-reports/`、`sapphire-reports/`、`通用/`、3 篇原始分析） | 历史修复报告、过程记录、事故复盘、原始证据，非必读 |

---

## 判断树

```
改代码？
├─ 是 → 取证(static/gdb/bot) → build.bat → 打包 → bot 采集 → 逐帧看图
│        渲染类先读 通用/10 + AXVJ/20 §6；数据类先读 AXVJ/10
└─ 否 → 按上表定位；涉及地址先 objdump 复核（原符号表已移除，见 归档/ruby-reports/109-符号表移除与已验证地址-20261219.md）
```

任何显示/行为问题，第一步是看 origin 同屏怎么显示，回答四问：
「谁打的、打在哪、宽度怎么算、占位符/后缀从哪来」。

---

## 五条铁律

1. 协议只加不改（`F7 00`、写入模型、hook 返回契约）。
2. 验收逐帧看图（墨量/像素统计/批量 diff 退出码不算）；未验收不批量拼图。
3. 产物绑 SHA256，旧截图作废。
4. **猜想不得落为文档**：任何结论没有真正应用到修复并在产物上验收通过前只能算猜想，禁止写进 `docs/`；
   未验证的方向只留在对话或 `work/` 草稿，BUG 修完并验收之后才写成根因。
5. **文档只记录、少新建（2026-12-22）**：默认不新建独立文档；一次修复收尾只更新 40 台账、00-总览、场景清单（+说明图），
   能压缩成代码注释的写进对应代码注释；专题文档文件名不带日期、原地更新；过程细节放 `归档/`。
   文档结论带适用前提（场景/存档/ROM SHA/日期）；与用户最新反馈冲突时以用户反馈和当前复现为准，先复现再查文档。

---

## 自检

```powershell
$env:PATH="C:\Windows\System32;C:\Program Files (x86)\Arm GNU Toolchain arm-none-eabi\14.2 rel1\bin;$env:PATH"
$env:PYTHONPATH="$PWD\src;$PWD\work\_pylibs"
C:\Python314\python.exe -c "import yaml,click,PIL;print('deps ok')"
```
