-- ============================================================================
-- master_ball_catch_pc.lua — 蓝宝石同步：all 存档：甜甜香气遇敌 → 背包大师球捕获
--                             → 不改名 → 队伍满自动送电脑 → 回野外
--
-- 默认存档：bot/scenes/POKEMON_SAPP_AXPJ00/saves/master_ball_catch_pc.sav
--   复制自 Ruby 场景 saves/master_ball_catch_pc.sav（用户 all 存档，SHA256 ee853648…）；
--   位置 Route121 (map 0:36) (42,12) 草地；队伍 6 只（满载），第 6 只 Lv13 带「甜甜香气」；
--   背包精灵球口袋第 1 格为 大师球（SB1+0x600，id 1）。
--
-- 固定对手（金手指，运行时改 ROM 域，不碰磁盘 ROM）：
--   蓝宝石日版 Route121 land wildPokemon = 0x08378BC8（WildPokemonHeader 0x083798D8，
--   rate 20，12 槽×4B）；12 槽全写 min=max=50、species=25（ピカチュウ）。
--   与 Ruby 版的差异：蓝宝石战斗 RAM（gBattleMons）地址与 Ruby 不同，本场景不写
--   敌方 BattleMon（不强锁招式/性别/个体），只固定物种与等级；验证目标是投大师球
--   提示与送电脑提示两处文本，捕获流程不受影响。
--
-- 流程：
--   读档 → 遇敌表金手指 → 宝可梦菜单选第 6 只甜甜香气 → 遇敌
--   → 战斗背包 → 精灵球口袋第 1 格 大师球 → 投球捕获 → 昵称询问按 B（不改名）
--   → 队伍 6 只已满，游戏自动把新捕获送往电脑 → 回野外
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

local IS_US = os.getenv("BOT_ROM_IS_US") == "1"
local WILD = IS_US and 0x0839CB80 or 0x08378BC8
local SPECIES = 25
local LEVEL = 50

L.preamble(api)
api.shot("mb_start")

-- ① 金手指：Route121 遇敌表 12 槽全写 皮卡丘 Lv50
local word = (SPECIES << 16) | ((LEVEL & 0xFF) << 8) | (LEVEL & 0xFF)
api.pokecart{
    { addr = WILD + 0x00, width = 4, value = word, note = "slot0 sp=25 lv50" },
    { addr = WILD + 0x04, width = 4, value = word, note = "slot1 sp=25 lv50" },
    { addr = WILD + 0x08, width = 4, value = word, note = "slot2 sp=25 lv50" },
    { addr = WILD + 0x0C, width = 4, value = word, note = "slot3 sp=25 lv50" },
    { addr = WILD + 0x10, width = 4, value = word, note = "slot4 sp=25 lv50" },
    { addr = WILD + 0x14, width = 4, value = word, note = "slot5 sp=25 lv50" },
    { addr = WILD + 0x18, width = 4, value = word, note = "slot6 sp=25 lv50" },
    { addr = WILD + 0x1C, width = 4, value = word, note = "slot7 sp=25 lv50" },
    { addr = WILD + 0x20, width = 4, value = word, note = "slot8 sp=25 lv50" },
    { addr = WILD + 0x24, width = 4, value = word, note = "slot9 sp=25 lv50" },
    { addr = WILD + 0x28, width = 4, value = word, note = "slot10 sp=25 lv50" },
    { addr = WILD + 0x2C, width = 4, value = word, note = "slot11 sp=25 lv50" },
}

-- ② 系统菜单 → 宝可梦 → 第 6 只（甜甜香气）→ 第 1 项野外招式
L.open_menu_at(api, L.MENU.POKEMON)
api.shot("mb_smenu_on_pokemon")
api.tap("A", 4, 90)
api.burst("mb_party_enter", 8, 6)
api.shot("mb_party")
for _ = 1, 5 do api.tap("DOWN", 4, 26) end
api.shot("mb_party_last")
api.tap("A", 4, 70)
api.shot("mb_action_menu")
api.tap("A", 4, 70)
api.burst("mb_cast", 10, 6)
api.shot("mb_after_cast")

-- ③ 遇敌
api.await{ any_of = { 0x0000, 0xBF40 }, timeout = 1500, tag = "battle" }
api.burst("mb_battle_trans", 16, 8)
api.wait(60)
api.shot("mb_battle_in")

-- ④ 开场台词推到主菜单（不写敌方 BattleMon：蓝宝石 RAM 地址与 Ruby 不同）
for i = 1, 3 do
    api.tap("A", 4, 40)
    api.burst(string.format("mb_intro%d", i), 10, 8)
end
api.tap("B", 4, 40)
api.burst("mb_menu_f", 8, 6)
api.shot("mb_menu")

-- ⑤ 战斗主菜单（FIGHT 左上 / BAG 右上）→ RIGHT 选背包 → A
api.tap("RIGHT", 4, 30)
api.shot("mb_on_bag")
api.tap("A", 4, 60)
api.burst("mb_bag_in", 8, 6)
api.shot("mb_bag")

-- ⑤补：道具口袋滚到最底「关闭背包」并拍说明框（BUG 取证）
api.tap("UP", 4, 20)
for _ = 1, 40 do api.tap("DOWN", 4, 8) end
api.burst("mb_bag_close_f", 8, 4)
api.shot("mb_bag_close")
for _ = 1, 40 do api.tap("UP", 4, 8) end
api.shot("mb_bag_top")

-- ⑥ 背包：どうぐ → RIGHT 一次切到 ボール 口袋
api.tap("RIGHT", 4, 45)
api.burst("mb_balls_f", 6, 6)
api.shot("mb_balls")

-- ⑦ 第 1 格大师球：A → 使用/取消菜单
api.tap("A", 4, 60)
api.burst("mb_master_use_f", 8, 6)
api.shot("mb_master_use")

-- ⑧ 选「使用」→ 不等待，立即逐帧拍（投出提示/投球起飞）；随后每 5 帧覆盖摇球/捕获全段
api.tap("A", 4)
api.burst("mb_use_dense", 90, 1, true)
api.burst("mb_throw_anim", 220, 5, true)
api.shot("mb_caught")
api.tap("A", 4, 60)
api.burst("mb_after_caught", 10, 6)
api.shot("mb_nick")

-- ⑨ 不改名：昵称询问（是/否）直接按 B（=否）；按完不等待，立即逐帧拍
--    （队伍已满：送电脑提示 + 「是/否」残框可能只有 1~2 帧，settle 会跳过）
api.tap("B", 4)
api.burst("mb_after_b_dense", 120, 1, true)
api.shot("mb_overworld_after")

return api.S
