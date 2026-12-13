-- _probe_shop_price.lua — 商店购买列表：价格行「缺元」取证
-- 存档：MauvilleCity_Mart_3-3.sav（10:7, 3,3；真商店档）
-- 流程：LEFT 面向店员 → 软 talk → A 欢迎语 → A 主菜单 → A 购买列表
--       光标下移到第 7 行（速度强化 350）与第 8 行（力量强化 500）并截图；
--       再滚动到第 9–12 项，确认长价格/元不回归。
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("p0_start")

api.tap("LEFT", 6, 40)
api.talk{ timeout = 200, soft = true }
api.burst("welcome_f", 10, 6)
api.shot("welcome")

api.tap("A", 4, 50)
api.shot("menu")
api.tap("A", 4, 50)
api.burst("buylist_f", 10, 6)
api.shot("buylist")

-- 第 7 行：速度强化 350（用户报告缺元）
for _ = 1, 6 do api.tap("DOWN", 4, 30) end
api.shot("row7")

-- 第 8 行：力量强化 500（对照组，有元）
api.tap("DOWN", 4, 30)
api.shot("row8")

-- 第 9-12 项：列表滚动后逐行截图，确认价格列左移不影响长价格/元
for i = 9, 12 do
    api.tap("DOWN", 4, 30)
    api.shot(string.format("row%d", i))
end

-- 退出：购买列表 → 商店菜单 → 告别
api.tap("B", 4, 40)
api.tap("B", 4, 40)
api.tap("B", 4, 40)
api.shot("closed")

return api.S
