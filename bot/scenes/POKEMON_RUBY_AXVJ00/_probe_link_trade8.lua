-- ============================================================================
-- _probe_link_trade8.lua — 双实例 Trade Center：延长时序，推进到交换动画
--
-- trade7 实测：两侧都能打开 SUMMARY/TRADE 菜单、光标都能移到「拿去交换」，
-- 但按 A 后 origin 进入「通信待机中」而 translated 落进了摘要页，
-- 两侧时序差导致未同步。本场景只把菜单之后的等待加长并多次确认：
--   菜单出现 wait 180 → DOWN wait 120 → A wait 180 → 连续 A（每 100 帧）
-- A 在通信待机画面上无副作用；若出现 YES/NO 对话框，也会被这次 A 确认。
-- 用法：python scripts/link/run_link.py --scene _probe_link_trade8 --timeout 1200
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l8_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.shot("l8_enter")

api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

for i = 1, 16 do
    api.tap("A", 5, 55)
    api.shot(string.format("l8_p%02d", i))
end

api.shot("l8_room")
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l8_seat")

-- 等待画面：每 180 帧拍一张，共 60 张
for i = 1, 60 do
    api.wait(60)
    if i % 3 == 0 then api.shot(string.format("l8_wait%02d", i)) end
end
api.shot("l8_choose")

-- 选宝可梦：按 A 选中第 1 只，等菜单完全稳定再操作
api.tap("A", 5, 120)
api.shot("l8_picked")
api.wait(180)
api.shot("l8_menu")

api.tap("DOWN", 5, 120)
api.shot("l8_menu_down")
api.tap("A", 5, 180)
api.shot("l8_confirm")

-- 连续确认：通信待机/YES 对话框/交换动画都被这一串 A 推进
for i = 1, 30 do
    api.tap("A", 5, 100)
    if i % 2 == 0 then api.shot(string.format("l8_c%02d", i)) end
end
api.shot("l8_end")
return api.S
