-- ============================================================================
-- battle_trainer_names.lua — 玩家对战（冠军大吾）宝可梦名显示正式场景
-- 存档：all_hof_cr.sav（由 all_champion.sav 经 derive_hof_champion_room.py
--       派生：EverGrandeCity_ChampionsRoom 16:4 (6,12)，读档即触发冠军战）
-- 覆盖：冠军战前 12 次 A 推进 → 金手指（我方 9999/电光一闪/钉 RNG）→
--       连按 A 打完大吾 6 只（盔甲鸟、摇篮百合、太古盔甲、念力土偶、巨金怪、
--       波士可多拉）→ 战胜/战败/称赞对白 → 奖金消息稳定停留。
-- 重点验收：玩家对战派宠文本 `冠军的大吾\n派出了××！` 中 4/5 字中文物种名
--           （摇篮百合、太古盔甲、念力土偶、波士可多拉）完整显示，不再被
--           StringGetEnd10 截成「3 字 + 孤立 F7(↑)」；3 字名作对照。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local P = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/profile.lua")
local GAMES = {}
for _, key in ipairs({ "ruby_jp", "ruby_us", "sapphire_jp", "sapphire_us" }) do
    GAMES[key] = { battle_mons = P[key].battle_mons, rng = P[key].rng }
end

return L.define_scene({
    games = GAMES,
    build = function(api, cfg)
        local PLAYER_BM = cfg.battle_mons
        local ADDR_RNG = cfg.rng
        L.preamble(api)
        api.shot("trn_start")

        -- 冠军战前对白 → 战斗转入 → 主菜单（帧 002..013）
        for i = 1, 12 do
            api.tap("A", 4, 60)
            api.shot(string.format("trn_talk%02d", i))
        end

        -- 冠军战金手指：我方攻/防/速/特攻/特防=9999，首招电光一闪（先制+1），
        -- 固定 RNG 避免会心一击等消息分叉；每回合先手一击必杀。
        api.poke{
            { addr = PLAYER_BM + 0x0C, width = 2, value = 98,   note = "move0=QuickAttack(98)" },
            { addr = PLAYER_BM + 0x02, width = 2, value = 9999, note = "atk=9999" },
            { addr = PLAYER_BM + 0x04, width = 2, value = 9999, note = "def=9999" },
            { addr = PLAYER_BM + 0x06, width = 2, value = 9999, note = "spe=9999" },
            { addr = PLAYER_BM + 0x08, width = 2, value = 9999, note = "spa=9999" },
            { addr = PLAYER_BM + 0x0A, width = 2, value = 9999, note = "spd=9999" },
            { addr = ADDR_RNG,         width = 4, value = 0x0000AAAA, note = "pin RNG" },
        }

        -- 战斗回合与战后对白：49 次 A 停在奖金消息
        -- `RoC获得了11600元奖金！`，覆盖六只对手全部派宠/倒下/战胜文本。
        for i = 1, 49 do
            api.tap("A", 4, 60)
            api.shot(string.format("trn_step%03d", i))
        end
        api.wait(180)
        api.shot("trn_end_hold")
        return api.S
    end,
})
