-- ============================================================================
-- _probe_hall_of_fame.lua — 冠军战 → 殿堂大合照 → 宝可梦名显示 正式场景
-- 存档：all_hof_cr.sav（由 all_champion.sav 经
--       scripts/saves/derive_hof_champion_room.py 派生：直接落在
--       EverGrandeCity_ChampionsRoom 16:4 (6,12)，读档即触发冠军战前剧情）
-- 覆盖：大吾冠军战前 6 页对话 → 对战转场 → 开场/派宠/主菜单；
--       金手指（我方能力 9999 + 首招电光一闪 + 钉 RNG）连按 A 秒杀大吾 6 只；
--       战胜/奖金 → 大吾、小遥、小田卷博士与真嗣结局对白 → 进入殿堂房间
--       （大吾带路对白）→ 机器记录 → 殿堂逐只展示 6 只
--       （`No. xxx 昵称/中文物种名`）→ 登入名人堂恭喜大合照 → 训练家单人 →
--       玩家信息（名字/IDNo./时间/联盟冠军恭喜）稳定停留。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()
local PLAYER_BM = 0x020247E0
local ADDR_RNG  = 0x03004818

L.preamble(api)
api.shot("hof_start")

-- 大吾对白 → 战斗转入 → 主菜单（帧 002..013）
for i = 1, 12 do
    api.tap("A", 4, 60)
    api.shot(string.format("hof_talk%02d", i))
end

-- 冠军战金手指：我方攻/防/速/特攻/特防=9999，首招电光一闪（先制+1），
-- 固定 RNG 避免会心一击等消息分叉；大吾队伍无先制/保护类招式，
-- 每回合先手一击必杀，敌方无行动机会。
api.poke{
    { addr = PLAYER_BM + 0x0C, width = 2, value = 98,   note = "move0=QuickAttack(98)" },
    { addr = PLAYER_BM + 0x02, width = 2, value = 9999, note = "atk=9999" },
    { addr = PLAYER_BM + 0x04, width = 2, value = 9999, note = "def=9999" },
    { addr = PLAYER_BM + 0x06, width = 2, value = 9999, note = "spe=9999" },
    { addr = PLAYER_BM + 0x08, width = 2, value = 9999, note = "spa=9999" },
    { addr = PLAYER_BM + 0x0A, width = 2, value = 9999, note = "spd=9999" },
    { addr = ADDR_RNG,         width = 4, value = 0x0000AAAA, note = "pin RNG" },
}

-- 连按 A 打完冠军战并推进结局对白/殿堂：114 次停在「联盟冠军！恭喜你！」
-- 玩家信息页（等待 A 继续制作人员名单之前）。
for i = 1, 114 do
    api.tap("A", 4, 60)
    api.shot(string.format("hof_step%03d", i))
end
api.wait(180)
api.shot("hof_end_hold")
return api.S
