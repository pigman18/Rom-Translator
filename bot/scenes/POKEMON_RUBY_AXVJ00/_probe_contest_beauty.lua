-- ============================================================================
-- _probe_contest_beauty.lua — Verdanturf 华丽大赛 Normal 组 · Beauty 类别
--
-- 与 _probe_contest_full 相同，只在「类别菜单」多按一次 DOWN，
-- 选第 2 类 Beauty，用于验收标题条「普通级别 美丽大赛」及蓝色类别色。
-- 存档 pc_warp.sav（mon=1 带传送术）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("cb_start")

api.warp{ map = "6:0", x = 5, y = 4, mon = 1 }
api.wait(150)
api.shot("cb_lobby")

api.poke{
    { sb1 = 0x5D8, width = 2, value = 266, note = "keyItems[10]=ContestPass" },
    { sb1 = 0x5DA, width = 2, value = 1, note = "qty=1" },
}

api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.tap("A", 5, 45)
api.tap("A", 5, 45)
api.tap("A", 5, 55)   -- 参赛
api.tap("DOWN", 4, 12) -- 类别 2 = Beauty
api.tap("A", 5, 60)   -- 类别 2
api.tap("A", 5, 60)   -- 队伍第 1 只
api.tap("A", 5, 60)   -- 确认
api.tap("A", 5, 90)   -- YES
api.wait(240)
api.shot("cb_enter")

for i = 1, 300 do
    api.tap("A", 5, 60)
    api.shot(string.format("cb_%03d", i))
    if i % 5 == 0 then
        api.burst(string.format("cb_b%03d_f", i), 4, 6)
    end
end
api.shot("cb_end")

return api.S
