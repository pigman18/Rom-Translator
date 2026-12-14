-- ============================================================================
-- _probe_link_trade10.lua — 对照实验：菜单打开后用 UP 选「拿去交换」
--
-- trade8/trade9 复现同一现象：两侧光标都在「拿去交换」，按 A 后 origin 进
-- 「通信待机中」，translated 却进「查看能力」摘要页。为区分「光标显示位置」
-- 与「游戏实际索引」，本场景只改一处：菜单打开后按 UP（从第一项绕到末项）
-- 而不是 DOWN，再按 A。
--   · translated 仍进摘要页 → A 与光标无关，需查菜单索引/绘制 hook；
--   · translated 进通信待机 → DOWN 处理异常（按一次被算两次之类）。
-- 用法：python scripts/link/run_link.py --scene _probe_link_trade10 --timeout 1200
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l10_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.shot("l10_enter")

api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

for i = 1, 16 do
    api.tap("A", 5, 55)
    api.shot(string.format("l10_p%02d", i))
end

api.shot("l10_room")
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l10_seat")

for i = 1, 60 do
    api.wait(60)
    if i % 3 == 0 then api.shot(string.format("l10_wait%02d", i)) end
end
api.shot("l10_choose")

api.tap("A", 5, 120)
api.shot("l10_picked")
api.wait(180)
api.shot("l10_menu")

-- 对照：UP 一次（从第一项绕到末项「拿去交换」）
api.tap("UP", 5, 120)
api.shot("l10_menu_up")
api.tap("A", 5, 60)
api.shot("l10_confirm")

for i = 1, 60 do
    api.wait(30)
    if i % 2 == 0 then api.shot(string.format("l10_x%02d", i)) end
end
api.shot("l10_end")
return api.S
