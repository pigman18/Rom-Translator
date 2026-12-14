-- ============================================================================
-- _probe_link_trade6.lua — 双实例 Trade Center：选宝可梦 → 交易确认画面
--
-- trade5 已实测两侧能进 link trade 选宝可梦界面。本场景在其基础上：
--   选宝可梦界面按 A 选中队伍第 1 只 → 等双方都选好 → 拍交易确认画面
--   （SUMMARY / TRADE 按钮那屏），确认这里是否有非文本固定图。
-- trade.c 源码：按钮走 Menu_PrintItems(19,15,2,gUnknown_0820C320)，
--   gUnknown_0820C320={TradeText_Summary2,TradeText_Trade2} —— 都是文本。
-- 本场景用截图验证：这屏是不是全文本、有没有英文固定图。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l6_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.burst("l6_enter_f", 10, 8)
api.shot("l6_enter")

-- 2F：(8,8) → RIGHT(9,8) → UP(9,5) → LEFT(7,5) → UP(7,4)，对 Trade Center 柜台按 A
api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

-- 对话 → YES → 保存
for i = 1, 16 do
    api.tap("A", 5, 55)
    api.shot(string.format("l6_p%02d", i))
end

-- 进 25:25：UP 撞桌椅墙停在 y=6，横移、上到触发点
api.shot("l6_room")
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l6_seat")

-- 等双方坐好、进入选宝可梦界面（长等 + 少量 A 确认）
for i = 1, 30 do
    api.wait(120)
    if i % 4 == 0 then api.shot(string.format("l6_w%02d", i)) end
end
api.shot("l6_choose")

-- 选宝可梦界面：按 A 选中队伍第 1 只（光标默认在第 1 只）
for i = 1, 12 do
    api.tap("A", 5, 60)
    api.shot(string.format("l6_s%02d", i))
end

-- 交易确认画面：多拍几张兜住 SUMMARY/TRADE 按钮出现
for i = 1, 20 do
    api.wait(120)
    if i % 3 == 0 then api.shot(string.format("l6_c%02d", i)) end
end
api.shot("l6_end")
return api.S
