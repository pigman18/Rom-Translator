-- ============================================================================
-- _probe_link_trade3.lua — 双实例 Trade Center：坐到位子并等待联动
--
-- 已实测 _probe_link_trade2 两侧能同进 25:25（Trade Center），但停在房间内
-- 等待。TradeCenter 地图坐标事件：
--   (4,5) → TradeCenter_EventScript_1A43F0（VAR_0x8005=0，sub_8083B5C）
--   (7,5) → TradeCenter_EventScript_1A43FA（VAR_0x8005=1）
-- 本场景进入房间后向上走到座椅触发点，然后长等联动。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l3_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.burst("l3_enter_f", 10, 8)
api.shot("l3_enter")

api.walk("LEFT", 7, 8, 600)
api.walk("UP", 7, 4, 600)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }
api.shot("l3_talk")

-- 对话 → YES → 保存
for i = 1, 14 do
    api.tap("A", 5, 55)
    api.shot(string.format("l3_p%02d", i))
end

-- 进入 25:25 后：走到 (7,5) 座椅触发点（坐标事件 x=7,y=5）
api.shot("l3_room")
api.await_pos(6, 8, 400, true)
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 8, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 8, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l3_seat")

-- 长等联动（另一侧也要坐好）
for i = 1, 40 do
    api.wait(90)
    api.tap("A", 5, 30)
    if i % 4 == 0 then api.shot(string.format("l3_w%02d", i)) end
end
api.shot("l3_end")
return api.S
