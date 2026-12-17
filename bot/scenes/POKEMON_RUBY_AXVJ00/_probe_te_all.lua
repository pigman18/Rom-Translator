-- ============================================================================
-- _probe_te_all.lua — 训练家之眼列表探测（all 存档）
--
-- 【目的】先摸清 all 存档的训练家之眼列表条目数、滚动与触底行为。
--   逐个 DOWN 截图；到达底部后重复状态可用于判断总条目数。
--
-- 【存档】all_nav_te.sav（用户 all 存档原样复制，2026-12-17）
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("overworld")

L.open_menu_at(api, L.MENU.NAV)
api.shot("nav_menu_on_item")
api.tap("A", 4, 90)
api.burst("nav_boot_f", 16, 8)
api.wait(60)
api.shot("nav_home")

api.tap("DOWN", 4, 20)
api.tap("DOWN", 4, 20)
api.shot("nav_on_trainer")
api.tap("A", 4, 90)
api.burst("te_enter_f", 12, 8)
api.wait(40)
api.shot("te_list_00")

for i = 1, 50 do
    api.tap("DOWN", 4, 12)
    api.shot(string.format("te_list_dn%02d", i))
end

return api.S
