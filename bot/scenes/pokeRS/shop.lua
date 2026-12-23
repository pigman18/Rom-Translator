-- shop.lua — 商店菜单/购买列表（Mart 存档）
-- 与 dialogue.lua 的区别：只走到商店菜单 + 购买列表，不做二次重开。
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("overworld")

-- 转向柜台（Mart 起点 3,3，店员在左侧）
api.tap("LEFT", 6, 40)
api.talk{ timeout = 300 }
api.wait(60)
api.shot("shop_welcome")

-- 欢迎语 -> 商店主菜单 -> 购买列表
api.tap("A", 4, 50)
api.shot("shop_menu")
api.tap("A", 4, 50)
api.shot("shop_buylist")

-- 购买第 1 项（精灵球 200 元）1 个：数量选择 → 确认购买 → 选「否」取消 → 再次购买确认
api.tap("A", 4, 80)
api.shot("shop_buy_qty")
api.tap("A", 4, 80)
api.shot("shop_buy_confirm")
api.tap("DOWN", 4, 30)
api.shot("shop_buy_no_sel")
api.tap("A", 4, 80)
api.shot("shop_buy_cancelled")
api.tap("A", 4, 80)
api.shot("shop_buy_qty2")
api.tap("A", 4, 80)
api.shot("shop_buy_confirm2")
api.tap("A", 4, 80)
api.shot("shop_buy_done")
api.tap("A", 4, 80)
api.shot("shop_buy_back")

-- 逐项下移（购买列表每项重绘）
for i = 2, 4 do
    api.tap("DOWN", 4, 30)
    api.shot(string.format("shop_item%d", i))
end

-- 退出购买列表到主菜单，改选「来卖东西」
api.tap("B", 4, 45)
api.shot("shop_menu_back")
api.tap("DOWN", 4, 30)
api.shot("shop_menu_sell_sel")
api.tap("A", 4, 60)
api.shot("shop_sell_list")

-- 卖第 1 个道具（伤药）1 个：数量 -> 确认 -> 是 -> 成交文本 -> 回到列表
api.tap("A", 4, 80)
api.shot("shop_sell_qty")
api.tap("A", 4, 80)
api.shot("shop_sell_confirm")
api.tap("A", 4, 80)
api.shot("shop_sell_done")
api.tap("A", 4, 80)
api.shot("shop_sell_back")
api.tap("A", 4, 80)
api.shot("shop_sell_back2")

-- 退出：卖出列表 -> 商店菜单 -> 告别 -> 关闭
api.tap("B", 4, 45)
api.shot("shop_menu_after_sell")
api.tap("B", 4, 45)
api.shot("shop_farewell")
api.tap("A", 4, 45)
api.shot("shop_closed")

return api.S
