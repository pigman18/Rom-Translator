-- ============================================================================
-- _probe_link_trade_5char.lua — 联机交换：五字中文名槽位边界专项
--
-- 使用 trade_5char.sav（队伍 slot0 = 多刺菊石兽 / 5 字中文名），只走到选宠
-- 首页与「拿去交换」摘要确认页，核对列表槽位和摘要名称行边界。
-- 用法：python scripts/link/run_link.py --scene _probe_link_trade_5char \
--         --origin-sav .../trade_5char.sav --trans-sav .../trade_5char.sav \
--         --work-dir work/_link_trade_5char
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)

api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

for _ = 1, 16 do
    api.tap("A", 5, 55)
end
api.wait(120)

api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.tap("A", 6, 40)

for _ = 1, 60 do
    api.wait(60)
end
api.shot("s5_home")

api.tap("A", 5, 120)
api.wait(180)
api.shot("s5_menu")
api.tap("UP", 5, 120)
api.shot("s5_menu_up")
api.tap("A", 5, 60)
for _ = 1, 60 do
    api.wait(30)
end
api.shot("s5_summary")
return api.S
