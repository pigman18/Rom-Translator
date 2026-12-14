-- ============================================================================
-- _probe_link_trade7.lua — 双实例 Trade Center：等待画面 → 拿去交换 → 交换动画
--
-- trade6 只到 SUMMARY/TRADE 确认菜单。本场景在 trade6 基础上：
--   1) 座椅后分段常拍，兜住「2人 せつぞく / 请稍等」等待画面；
--   2) 选宝可梦后打开确认菜单，DOWN 到「拿去交换」再按 A；
--   3) 长拍交换动画 / 成交确认。
-- trade.c 源码：确认菜单走 Menu_PrintItems(19,15,2,gUnknown_0820C320)，
--   gUnknown_0820C320={TradeText_Summary2,TradeText_Trade2}（两项文本）。
-- 用法：python scripts/link/run_link.py --scene _probe_link_trade7 --timeout 1200
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l7_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.shot("l7_enter")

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
    api.shot(string.format("l7_p%02d", i))
end

-- 进 25:25：UP 撞桌椅墙停在 y=6，横移、上到触发点
api.shot("l7_room")
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.shot("l7_seat")

-- 等待画面：每 180 帧拍一张，共 60 张；兜住连接握手/等待提示
for i = 1, 60 do
    api.wait(60)
    if i % 3 == 0 then api.shot(string.format("l7_wait%02d", i)) end
end
api.shot("l7_choose")

-- 选宝可梦：按 A 选中第 1 只，打开 SUMMARY/TRADE 确认菜单
api.tap("A", 5, 90)
api.shot("l7_picked")
api.wait(60)
api.shot("l7_menu")

-- 光标默认「查看能力」；DOWN 一次到「拿去交换」
api.tap("DOWN", 5, 40)
api.shot("l7_menu_down")
api.tap("A", 5, 60)
api.shot("l7_trade_confirm")

-- 交换动画 / 成交：长拍兜住动画每一段
for i = 1, 80 do
    api.wait(60)
    if i % 2 == 0 then api.shot(string.format("l7_x%02d", i)) end
end
api.shot("l7_end")
return api.S
