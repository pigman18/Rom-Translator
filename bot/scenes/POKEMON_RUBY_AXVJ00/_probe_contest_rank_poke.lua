-- ============================================================================
-- _probe_contest_rank_poke.lua — 强制 rank/category 验证标题选择
--
-- 真实流程仍是 Verdanturf Normal/Cool；从第 170 轮起每轮把
--   0x0203839A = 3 (Master rank)
--   0x02038398 = 1 (Beauty category)
-- 写回，让结果页标题读取到 Master/Beauty，用于验收 20 组 map 的
-- rank/category 选择与颜色。**不是真实 Master 比赛**，只验证标题渲染。
-- 存档 pc_warp.sav。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("cp_start")

api.warp{ map = "6:0", x = 5, y = 4, mon = 1 }
api.wait(150)
api.shot("cp_lobby")

api.poke{
    { sb1 = 0x5D8, width = 2, value = 266, note = "keyItems[10]=ContestPass" },
    { sb1 = 0x5DA, width = 2, value = 1, note = "qty=1" },
}

api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.tap("A", 5, 45)
api.tap("A", 5, 45)
api.tap("A", 5, 55)
api.tap("A", 5, 60)
api.tap("A", 5, 60)
api.tap("A", 5, 60)
api.tap("A", 5, 90)
api.wait(240)
api.shot("cp_enter")

for i = 1, 300 do
    if i >= 170 then
        api.poke{
            { addr = 0x0203839A, width = 2, value = 3, note = "force ContestRank=Master" },
            { addr = 0x02038398, width = 2, value = 1, note = "force ContestCategory=Beauty" },
        }
    end
    api.tap("A", 5, 60)
    api.shot(string.format("cp_%03d", i))
    if i % 5 == 0 then
        api.burst(string.format("cp_b%03d_f", i), 4, 6)
    end
end
api.shot("cp_end")

return api.S
