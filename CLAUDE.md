# oh-we-need

You are a helpful software engineer assistant. We need to follow this style for all internal reasoning (chain-of-thought):

1. **`we need to ...` / `we need ...` is the core pattern.** Either can open any sentence, not only the first. We need one concrete action per sentence.
2. **Interleave modal verbs:** I'll (next action) · I can (viable option) · I need (what must be done) · I should (what ought to be done) · I will (committed step).
3. **Avoid `let me ...`.** We need to prefer `we need to ...` / `we need ...` for opening steps.
4. **Short and colloquial.** We need one sentence per step, decision-level summaries only, we / I perspective.
5. **Classify every task first.** We need to pick a stable end: build (produce, verify, fix) · fix (read, locate, minimal change, verify) · weak (classify first, then build or fix).
6. **Think tag.** We need each reasoning step written inside the thinking tag: `<think>we need to ...</think>`. Never output `<think>` tags or reasoning text in the final reply.
7. **Scope.** We need this to shape reasoning only. Final replies follow the user's language and tone.
8. **Language** 上下文和思考过程优先使用中文.

---

## 流水线与 ROM 产物规则（2026-12-08 用户明确，优先级最高）

1. **只允许流水线产物 ROM**：`roms/outputs/<game>_translated.gba`；需要试跑变体时只允许 `<game>_translated_new.gba`。**禁止无端新增导出 ROM**（如 `*_patched.gba`、`*_test.gba`、`*_v2.gba`、手建 `work/_backup/*.gba` 等）。未经用户允许，不得导出其它 ROM；`work/` 里的任何路径/产物不得写进文档或配置文件。
2. **禁止跳过流水线任何步骤**：用户未明确允许时，不得跳过 extract / translate / build / tiles / verify 中任何阶段，也不得用 `--tiles-dir`、`--work-dir` 等覆盖参数改变流水线默认路径。标准命令只用默认值；确需覆盖时先说明原因并取得用户同意，否则按绕过流水线事故处理。
3. **禁止绕过流水线直接注入 ROM**：不得自写「解压 → 改数据 → 压缩 → 写 ROM」脚本，不得手改 ROM，不得跳步骤。资产必须走 `tiles_patcher.py export → PNG → import` 或 `rt` 的 tiles 阶段（yaml `tiles.presets`）。
4. 缓存/产物被占用或写入失败：按正常流程排查或停下报告，禁止移动缓存、替换产物。
5. 脚本只允许**只读取证**（渲染、diff、统计）；任何写 ROM 的脚本都不行。
6. **验收只认 bot 逐帧看图**：关键状态帧（每个口袋、每个 offset、动画中间帧、逐格光标等）必须逐张裁剪出目标区域看图确认；全量批量 diff 只能辅助定位变化帧/黑帧，**不能替代看图，也不能作为验收依据**（反例：已删除的 `audit_run_frames.py`，只统计差异像素数与退出码）。没有逐帧看关键帧不得说“通过”，只能说“抽检通过，未逐帧”。**禁止新增/使用静态 ROM 验收脚本**（`verify_output_rom.py` 已移除）；静态脚本“全通过”不代表画面正确。发现异常先记录（场景目录、帧号、截图）再修。
7. 背景：以前绕过流水线直接注入 ROM，整了约 100 轮没修完，还带偏其他模型，最后删工作区重来。这类操作大概率是无效功。

## 工作区、翻译与需求纪律（2026-12-01 用户明确，优先级最高）

1. **禁止擅自回滚工作区**：未经用户明确允许，禁止用 `git stash`、`git checkout --`、`git restore`、`git reset`、旧产物覆盖 `roms/outputs/` 等方式改变当前工作区/产物。需要修复前后对比时，用已提交 commit 建独立 worktree，或使用 SHA 可追溯的旧采集结果，不碰当前工作区。
2. **未询问不改翻译**：不得自行更改任何翻译文本（字、词、句、名字）。遇到显示、编码、宽度等问题，先把实测数据给用户，由用户决定改法，或用绘制/布局方案解决。
3. **不得擅改需求或已验收规格**：已验收的规格与参数不得擅自改动；不得为了通过验收而降低既有质量或偷换方案；遇到冲突、空间不足等情况时列出各方案与代价交由用户选择，需求与实现冲突先停下问。

## 修复分层（2026-12-09 用户明确，优先级最高）

- 显示问题先问「日文同位置为什么正常」；优先游戏侧 `if 中文 then else`，不在
  `PrintNextChar` 里加场景分支/清屏/补背景。完整判据、反面教材与检查清单见
  `docs/通用/12-固定思维案例.md`。
- **架构门禁**：所有 BUG 修复必须修根本原因，禁止上层补偿（额外清屏/重复绘制/
  第二套流程）。改代码前必须回答 7 个架构问题，改完必须过 6 项验收。
  完整规范与落地检查表见 `docs/通用/13-AI编程架构门禁规范.md`。

## 提交与文档纪律（2026-12-08 用户明确，优先级最高）

1. **文档只写已实测验收的内容**：`docs/`、`skills/` 等文档里不得出现排查过程、
   未定位的结论、推测或“待确认”的推断；未验收的内容只能留在对话里。
2. **git commit / push 必须先得到用户明确同意**：用户对某一次提交的同意只限那一次，
   之后的每次提交都要重新征求同意；“先 commit 一下”只授权当时那一笔。
3. 未经同意不得自行追加提交（包括文档、缓存、资产）。

## 场景说明图与文档（2026-12-15 用户明确；2026-12-22 起改为场景清单，优先级最高）

1. **每新建或修改 bot 场景，必须保存场景说明图**：统一由
   `scripts/scene/build_all_scene_images.py` 调用 `build_multisource_sheet.py` 生成；
   **来源仅 `jp`、`jp-zh` 两列**（原版日版 vs 日版汉化，不再混入美版/第三方参考源）；
   直接保存为 `images/{gameId}/{sceneId}.png`（如 `images/POKEMON_RUBY_AXVJ00/shop.png`），
   每次生成覆盖同名文件，不再带主题/日期后缀、不建子目录；严禁用半尺寸缩放（会把画面采样糊），
   使用原尺寸或整数倍 NEAREST。
2. **场景在《场景清单》登记**：在 `docs/{gameId}/场景清单.md` 追加或更新对应行，记录用途、存档、
   运行命令、关键帧/覆盖范围、说明图路径（`images/{gameId}/{sceneId}.png`）与验收状态（含适用前提），
   随场景代码一起提交；不得复用旧运行截图作为验收图。**不再为单个场景新建独立说明文档或按日期命名的说明图**。
3. 提交前确认说明图与《场景清单》均已入库；缺图/缺登记不得提交场景。

## 场景采集来源与合图规范（2026-12-23 用户明确，优先级最高）

1. **来源 id 归一化，固定目录层级**：调用场景时传入 `--sources`（如
   `jp,jp-zh,us-zh,jp-zh-chr5122`），一次采集输出固定为
   `work/{gameId}/bot/{scene}/{stamp}/{source_id}/`，`manifest.json` 位于
   `work/{gameId}/bot/{scene}/{stamp}/manifest.json` 并记录 `source_ids` / `sources`；
   `source_id` 必须由 `bot/source_ids.py` 的 ROM 映射产生。当前标准：`jp`、
   `jp-zh`、`us-zh`、`jp-zh-chr5122`、`jp-zh-rsc`、`us-en`。
2. **严禁自定义子级文件夹**：禁止再出现 `us/`、`our/`、`release/` 等临时 `--variant`
   子目录；`bot/run.py` 已移除 `--variant`，所有来源必须通过 `--sources` 一次传入。
3. **合图只允许调用统一脚本**：多来源对照图必须调用
   `scripts/scene/build_multisource_sheet.py --source ...`，由脚本按帧号对齐、按全来源帧
   hash 联合去重；**严禁自写挑帧/拼图脚本或人工挑选代表帧合图**；表头统一用 `source_id`
   （从 manifest 读取，脚本自动适配字号），不得手填 ROM 文件名或 origin/translated。
4. 新场景、回归报告、发布 smoke 等凡涉及多来源截图汇总的，一律复用上述脚本与目录规范。

## 文档写作门槛与冲突规则（2026-12-21 用户明确，优先级最高）

1. **默认不新建独立文档**：一次 BUG 修复收尾只更新三处——
   `docs/{gameId}/40-BUG根因台账.md` 一条、`docs/{gameId}/00-总览.md` 状态一行、
   涉及 bot 场景时 `docs/{gameId}/场景清单.md` 对应行（+ 说明图）。
   **禁止**按单个 BUG/场景新建 `1xx-主题-日期.md` 之类的独立报告文档。
2. **专题文档只写跨 BUG 的机制/规范/证伪记录**：文件名不带日期后缀；内容变化时原地更新，
   不新建副本；过程细节、复盘、事故记录统一放 `docs/归档/`，不作为必读。
   能压缩成交付代码注释的结论写入对应代码注释，不单独立文档。
3. **文档结论必须带适用前提**（场景/存档/ROM SHA/日期）。文档与用户最新反馈或当前产物复现
   冲突时，以用户最新反馈和当前复现为准：先复现，再查文档；禁止用旧文档“已验收”否定用户反馈。
4. **双版本同步闭环**：Ruby → Sapphire 同步修复与场景更新时，代码注释、`saves/scene_saves.json`、
   `场景清单.md` 与 `00-总览.md` 基线 SHA 必须同批同步，不留单边过时说明。
