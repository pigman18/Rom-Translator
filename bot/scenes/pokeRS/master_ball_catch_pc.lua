-- ============================================================================
-- master_ball_catch_pc.lua — 公共场景（美日红蓝宝石）：all 存档：甜甜香气遇敌 → 金手指固定对手 → 背包大师球捕获
--                             → 不改名 → 送电脑 → 进 PC 查看
--
-- 默认存档：各游戏 bot/scenes/<gameId>/saves/master_ball_catch_pc.sav
--   由用户当前 all 存档 roms/outputs/POKEMON_RUBY_AXVJ00_translated_all.sav 复制，
--   位置 Route121 (map 0:36) (42,12) 草地；队伍 6 只（满载），第 6 只 Lv13 带「甜甜香气」；
--   背包精灵球口袋第 1 格为 大师球（SB1+0x600，id 1）。
--
-- 固定对手（金手指，运行时改内存/ROM 域，不碰磁盘 ROM）：
--   ① 遇敌表：Route121 land wildPokemon = 0x08378BD0（WildPokemonHeader 0x083798E0，
--      rate 20），12 槽全部写 min=max=50、species=25（ピカチュウ）。实测两条 header
--      候选里 0x083798E0 的 landMonsInfo→wildPokemon 指针合法，另一条 0x08308820 是指针垃圾。
--      源码 ChooseWildMonIndex_Land() 12 档同物种 ⇒ 随机性被消灭。
--   ② 战斗开场后、对手锁招前写敌方 BattleMon（gBattleMons 0x020247E0，+0x58 = 敌位）：
--      struct BattlePokemon（tools/pokeruby/include/pokemon.h）：
--        +0x00 species u16；+0x0C moves[4] u16；+0x24 pp[4] u8；+0x2A level u8；
--        +0x48 personality u32。
--      固定：species=25、level=50、moves=でんきショック(84)/でんげきは(351)/
--            かみなり(87)/こうそくいどう(97)、pp=30/10/15/20；
--            personality=0x0000000A → GetBoxMonGender: genderRatio(127) > (pid & 0xFF)=10
--            ⇒ 雌（♀）。
--
-- 流程：
--   读档 → 遇敌表金手指 → 宝可梦菜单选第 6 只甜甜香气 → 遇敌 → 写敌方 BattleMon
--   → 战斗背包（滚到底拍「关闭背包」说明）→ 精灵球口袋第 1 格 大师球 → 投球捕获
--   → 昵称询问按 B（不改名）
--   → 队伍 6 只已满，游戏自动把新捕获送往电脑 → 回野外
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local P = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/profile.lua")

local GAMES = {
    ruby_jp = { wild = P.ruby_jp.wild, battle_mons = P.ruby_jp.battle_mons },
    ruby_us = { wild = P.ruby_us.wild, battle_mons = P.ruby_us.battle_mons },
    sapphire_jp = { wild = P.sapphire_jp.wild, battle_mons = P.sapphire_jp.battle_mons },
    sapphire_us = { wild = P.sapphire_us.wild, battle_mons = P.sapphire_us.battle_mons },
}

return L.define_scene({
    games = GAMES,
    build = function(api, cfg)
        local SPECIES = 25
        local LEVEL = 50
        local WILD = cfg.wild
        local ENEMY_BM = cfg.battle_mons + 0x58
        local ENEMY_MOVES = ENEMY_BM + 0x0C
        local ENEMY_PP = ENEMY_BM + 0x24
        local ENEMY_PERSONALITY = ENEMY_BM + 0x48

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

        -- ④ 开场台词推一页后：写敌方 BattleMon（对手锁招/主菜单之前）
        api.tap("A", 4, 40)
        api.burst("mb_intro1", 10, 8)

        local function lock_enemy(tag)
            api.poke{
                { addr = ENEMY_BM + 0x00, width = 2, value = SPECIES,
                  note = tag .. " species=25" },
                { addr = ENEMY_MOVES + 0, width = 4, value = 84 | (351 << 16),
                  note = tag .. " moves0/1=84,351" },
                { addr = ENEMY_MOVES + 4, width = 4, value = 87 | (97 << 16),
                  note = tag .. " moves2/3=87,97" },
                { addr = ENEMY_PP, width = 4, value = 0x140F0A1E,
                  note = tag .. " pp=30,10,15,20" },
                { addr = ENEMY_BM + 0x2A, width = 1, value = LEVEL,
                  note = tag .. " level=50" },
                { addr = ENEMY_PERSONALITY, width = 4, value = 0x0000000A,
                  note = tag .. " pid low=0x0A -> female" },
            }
            api.probe{ addr = ENEMY_BM, len = 0x58, tag = tag .. "_enemy_bm" }
        end

        lock_enemy("mb_lock_intro")

        for i = 2, 3 do
            api.tap("A", 4, 40)
            api.burst(string.format("mb_intro%d", i), 10, 8)
        end
        api.tap("B", 4, 40)
        api.burst("mb_menu_f", 8, 6)
        api.shot("mb_menu")
        lock_enemy("mb_lock_menu")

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
    end,
})
