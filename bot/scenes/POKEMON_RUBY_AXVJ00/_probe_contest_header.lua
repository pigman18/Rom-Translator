-- ============================================================================
-- _probe_contest_header.lua — 华丽大赛结果页标题条写监视专用短场景
--
-- 目的：当前产物下，结果页 BG2 行1/列3 仍是日文标题。
--   `_probe_contest_full` 实测第 185 次 A 出现结果页；本场景只推进到该页，
--   配合 `run.py --gdb-watch 0x0600E006` 抓「谁写、写成什么、PC/LR」。
--   不用于验收。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("ch_start")

api.warp{ map = "6:0", x = 5, y = 4, mon = 1 }
api.wait(150)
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

for i = 1, 192 do
    api.tap("A", 5, 60)
    if i >= 180 or i % 10 == 0 then
        api.shot(string.format("ch_%03d", i))
    end
end
api.shot("ch_end")

return api.S
