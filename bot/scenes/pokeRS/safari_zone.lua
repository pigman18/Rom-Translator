-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档129: 默认 `safari_zone.sav`（`Route121_SafariZoneEntrance` 23:0 (9,4) 付费口前，队伍 6 只第 6 只 Lv13 甜甜香气）；不用 warp/pokecart/RNG；98 帧关键 002/007/009/020/048/057–061/098。
-- ============================================================================
-- safari_zone.lua — 狩猎地带（沙湖乐园）完整流程验收场景（all 存档）
--
-- 存档：bot/scenes/POKEMON_RUBY_AXVJ00/saves/safari_zone.sav
--       由用户 all 存档原样复制，位于 Route121_SafariZoneEntrance 23:0 (9,4)，
--       队伍 6 只，第 6 只带「甜甜香气」。
--
-- 流程：
--   1) 读档（付费口前 (9,4)）→ 左走 1 格到 (8,4) 触发付款 → 对话确认进入
--   2) 进入 SafariZone_Southeast 26:3 (32,35) → 左走到草地 (22,35)
--   3) START 菜单（Safari 版：第 1 项是结束狩猎，第 3 项是宝可梦）
--      → 宝可梦 → 第 6 只 → 第 1 项（甜甜香气）→ 遇敌
--   4) 战斗开场 → Safari 四格菜单（精灵球/树果块/靠近/逃跑）逐格选中
--   5) 投狩猎球，观察投球文本与结果
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("sv_start")

-- 左走 1 格到 (8,4) 触发付费对话
api.walk("LEFT", 8, 4, 240, false, 10)
api.wait(30)
api.shot("sv_counter")
api.shot("sv_pay_prompt")

-- 付款对话：确认扣 500，逐次截图覆盖 showmoneybox → removemoney → updatemoneybox
for i = 1, 10 do
    api.tap("A", 4, 100)
    api.shot(string.format("sv_pay_%d", i))
end
api.wait(240)
api.shot("sv_safari_in")

-- 进入 26:3 后向左走到草丛边 (22,35)，再踩进草丛 (22,34)
api.walk("LEFT", 22, 35, 900, true, 10)
api.shot("sv_grass")
api.walk("UP", 22, 34, 160, true, 10)
api.shot("sv_grass_in")

-- Safari 版 START 菜单：RETIRE / POKEDEX / POKEMON / BAG / PLAYER / OPTION / EXIT
-- 首次打开光标在第 1 项（RETIRE），按 2 次 DOWN 选中第 3 项 POKEMON
api.tap("START", 4, 60)
api.shot("sv_smenu")
api.tap("DOWN", 4, 16)
api.tap("DOWN", 4, 16)
api.shot("sv_smenu_sel")
api.tap("A", 4, 90)
api.burst("sv_party_in", 6, 6)
api.shot("sv_party")

-- 第 6 只（甜甜香气）
for _ = 1, 5 do api.tap("DOWN", 4, 26) end
api.shot("sv_party_last")
api.tap("A", 4, 70)
api.shot("sv_action_menu")
api.tap("A", 4, 70)
api.burst("sv_cast", 10, 6)
api.shot("sv_after_cast")

-- 遇敌
api.await{ any_of = { 0x0000, 0xBF40 }, timeout = 1500, tag = "battle" }
api.burst("sv_battle_trans", 16, 8)
api.wait(60)
api.shot("sv_battle_in")

-- 战斗开场台词（1 页）→ 四格选项菜单
api.tap("A", 4, 80)
api.burst("sv_menu_in", 8, 8)
api.shot("sv_menu_ball")
api.tap("RIGHT", 4, 30)
api.shot("sv_menu_pokeblock")
api.tap("DOWN", 4, 30)
api.shot("sv_menu_run")
api.tap("LEFT", 4, 30)
api.shot("sv_menu_go_near")
api.tap("UP", 4, 30)
api.shot("sv_menu_ball_back")

-- 选中精灵球并投掷
api.tap("A", 4, 80)
api.burst("sv_throw", 36, 6)
api.shot("sv_throw_end")

return api.S
