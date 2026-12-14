-- ============================================================================
-- _probe_link_trade4.lua — 双实例 Trade Center：坐好后长时间同步确认
--
-- _probe_link_trade3 已实测两侧能同进 25:25 并坐到位子；本场景在坐好后
-- 用「长 wait + 单次 A」循环，给两侧足够时间互相等待并确认「2人 せつぞく」，
-- 目标是拍到 link trade 菜单（含 TRADE 固定图）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l4_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.burst("l4_enter_f", 10, 8)
api.shot("l4_enter")

api.roam{ seq = { "LEFT" }, steps = 1 }
api.roam{ seq = { "UP" }, steps = 4 }
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

-- 对话 → YES → 保存（多按几次兜住两次存档确认）
for i = 1, 16 do
    api.tap("A", 5, 55)
    api.shot(string.format("l4_p%02d", i))
end

-- 进房后走到座椅
api.shot("l4_room")
api.await_pos(6, 8, 400, true)
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 8, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 8, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l4_seat")

-- 长等 + 同步确认：每次等 150 帧再按一次 A，共 60 次
for i = 1, 60 do
    api.wait(150)
    api.tap("A", 6, 40)
    if i % 3 == 0 then api.shot(string.format("l4_c%02d", i)) end
end
api.shot("l4_end")
return api.S
