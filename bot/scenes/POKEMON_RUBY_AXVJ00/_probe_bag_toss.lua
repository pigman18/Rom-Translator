-- ============================================================================
-- _probe_bag_toss.lua — 【临时探针】背包「丢弃」流程
-- 核对与电脑道具仓库共用的三串：数量询问 / 丢弃确认 / 丢弃结果。
-- 用完即删，不入正式场景。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
L.open_menu_at(api, L.MENU.BAG)
api.tap("A", 4, 90)
api.shot("bt_00_bag")
api.tap("A", 4, 60)
api.shot("bt_01_item_menu")
for _ = 1, 2 do api.tap("DOWN", 4, 20) end
api.shot("bt_02_on_toss")
api.tap("A", 4, 60)
api.shot("bt_03_howmany")
api.tap("RIGHT", 4, 30)
api.shot("bt_04_howmany_11")
api.tap("A", 4, 60)
api.shot("bt_05_confirm")
api.tap("A", 4, 90)
api.shot("bt_06_result")
api.tap("A", 4, 60)
api.shot("bt_07_after")

return api.S
