-- ============================================================================
-- _probe_link_trade9.lua — 双实例 Trade Center：确认后纯等待，不按 A
--
-- trade8 实测：044 两侧光标都在「拿去交换」，045 按 A 后 origin 进入
-- 「通信待机中」而 translated 落进摘要页（随后 A 连按又弹出「是否」框），
-- 048 两侧都进了 GBA 无线适配器动画，但 053 又退回菜单/等待框。
-- 结论：确认后反复按 A 会打断交换流程。本场景确认只按一次 A，之后纯等待
-- 并定时截图，让交换动画自己播完。
-- 用法：python scripts/link/run_link.py --scene _probe_link_trade9 --timeout 1200
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l9_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.shot("l9_enter")

api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

for i = 1, 16 do
    api.tap("A", 5, 55)
    api.shot(string.format("l9_p%02d", i))
end

api.shot("l9_room")
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l9_seat")

-- 等待画面
for i = 1, 60 do
    api.wait(60)
    if i % 3 == 0 then api.shot(string.format("l9_wait%02d", i)) end
end
api.shot("l9_choose")

-- 选宝可梦 → 确认菜单 → 拿去交换
api.tap("A", 5, 120)
api.shot("l9_picked")
api.wait(180)
api.shot("l9_menu")
api.tap("DOWN", 5, 120)
api.shot("l9_menu_down")
api.tap("A", 5, 60)
api.shot("l9_confirm")

-- 纯等待：不按任何键，让交换动画自己播完（1800 帧游戏时间）
for i = 1, 60 do
    api.wait(30)
    if i % 2 == 0 then api.shot(string.format("l9_x%02d", i)) end
end
api.shot("l9_end")
return api.S
