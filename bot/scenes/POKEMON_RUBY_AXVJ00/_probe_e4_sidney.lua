-- ============================================================================
-- _probe_e4_sidney.lua — 冠军战首天王（四天王 Sidney/花月）正式场景
-- 存档：all_champion.sav（EverGrandeCity_SidneysRoom 16:0 (6,6)，面向花月）
-- 覆盖：战前 5 页对话 → 对战转场 → 开场「四天王的……发起了挑战！」
--       → 我方出场/特性提示 → 战斗主菜单 → 金手指（我方攻/防/速/特攻/特防
--       =9999 + 首招改为电光一闪）→ 连按 A 自动「战斗→电光一闪」
--       先手打完全部 5 只 → 战胜/战败台词/奖金 → 返回地图后的 3 页战后对白
--       → 对话框关闭回地图。
-- 说明：首招电光一闪（先制+1）配速度 9999 抢在对手前击杀；每次进入新一只
--       对手的主菜单时把其 4 个招式槽写成「跃起」(Splash, 150)，避免其使用
--       保护/击掌奇袭等先制或变化招式造成回合数分叉，保证流程固定。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

local PLAYER_BM = 0x020247E0
local ENEMY_BM  = PLAYER_BM + 0x58
local ADDR_RNG  = 0x03004818

L.preamble(api)
api.shot("e4_start")

local talk_names = {
    "e4_dlg1", "e4_dlg2", "e4_dlg3", "e4_dlg4", "e4_dlg5",
    "e4_transition", "e4_battle_black", "e4_battle_bg", "e4_intro",
    "e4_sendout", "e4_hpbox1", "e4_hpbox2", "e4_ability", "e4_menu",
}
api.tap("A", 4, 80)
api.shot(talk_names[1])
for i = 2, 14 do
    api.tap("A", 4, 70)
    api.shot(talk_names[i])
end

-- 主菜单：写入我方战斗数值 9999（秒杀）+ 首招改为电光一闪（先制+1，
-- 速度9999 抢在对手击掌奇袭之前击杀，固定每回合行动顺序）+ 固定 RNG。
api.probe{ addr = PLAYER_BM, len = 0x58, tag = "player_menu0" }
api.probe{ addr = ENEMY_BM,  len = 0x58, tag = "enemy_menu0" }
api.poke{
    { addr = PLAYER_BM + 0x0C, width = 2, value = 98,   note = "move0=QuickAttack(98)" },
    { addr = PLAYER_BM + 0x02, width = 2, value = 9999, note = "atk=9999" },
    { addr = PLAYER_BM + 0x04, width = 2, value = 9999, note = "def=9999" },
    { addr = PLAYER_BM + 0x06, width = 2, value = 9999, note = "spe=9999" },
    { addr = PLAYER_BM + 0x08, width = 2, value = 9999, note = "spa=9999" },
    { addr = PLAYER_BM + 0x0A, width = 2, value = 9999, note = "spd=9999" },
    { addr = ADDR_RNG,         width = 4, value = 0x0000AAAA, note = "pin RNG" },
}
local function tame_enemy(tag)
    api.poke{
        { addr = ENEMY_BM + 0x0C, width = 2, value = 150, note = tag .. ".move0=Splash(150)" },
        { addr = ENEMY_BM + 0x0E, width = 2, value = 150, note = tag .. ".move1=Splash(150)" },
        { addr = ENEMY_BM + 0x10, width = 2, value = 150, note = tag .. ".move2=Splash(150)" },
        { addr = ENEMY_BM + 0x12, width = 2, value = 150, note = tag .. ".move3=Splash(150)" },
    }
end
tame_enemy("mightyena")
api.probe{ addr = PLAYER_BM, len = 0x30, tag = "player_menu0_after_poke" }

-- 依次：主菜单/行动本身固定，每到新的一只对手的主菜单就把它的招式改成跃起。
-- 39 次 A 恰好停在战后 3 页对白结束、对话框关闭回到地图的一帧。
local function taps(a, b)
    for i = a, b do
        api.tap("A", 4, 65)
        api.shot(string.format("e4_battle_%02d", i))
    end
end
taps(1, 6)       -- 16..21：大狼犬战斗结束 → 阿勃梭鲁主菜单
tame_enemy("absol")
taps(7, 13)      -- 22..28：阿勃梭鲁战斗结束 → 梦歌仙人掌主菜单
tame_enemy("cacturne")
taps(14, 19)     -- 29..34：梦歌仙人掌战斗结束 → 巨牙鲨主菜单
tame_enemy("sharpedo")
taps(20, 27)     -- 35..42：巨牙鲨战斗结束 → 狡猾天狗主菜单
tame_enemy("shiftry")
taps(28, 39)     -- 43..54：击败狡猾天狗 → 战胜/战败/奖金 → 地图战后 3 页 → 关闭
return api.S
