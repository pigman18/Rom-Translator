-- ============================================================================
-- starter_choose.lua — 初始宝可梦选择界面（label 两行 + 左右切换 + 确认框）
--
-- 【到达目标】主存档 Route101 8:14（停在初始宠前）→ A 进入选择界面
--   → LEFT/LEFT、RIGHT/RIGHT 遍历 木守宫/火稚鸡/水跃鱼 三只的 label
--   → A 进「决定选这只宝可梦吗？」→ B 返回（验证清旧 label 后重绘）
--
-- 【存档】starter_choose.sav（2026-12-17 复制自主存档
--   roms/outputs/POKEMON_RUBY_AXVJ00_translated.sav，SHA 51ffac5c…）
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("overworld")

-- A：进入初始宠选择画面（默认下标 1 = 火稚鸡）
api.tap("A", 10, 60)
api.shot("starter_torchic")

-- LEFT：木守宫（下标 0）
api.tap("LEFT", 10, 50)
api.shot("starter_treecko")
api.tap("LEFT", 10, 50)          -- 已在最左，不动
api.shot("starter_left_edge")

-- RIGHT：回火稚鸡
api.tap("RIGHT", 10, 50)
api.shot("starter_torchic_again")

-- RIGHT：水跃鱼（下标 2）
api.tap("RIGHT", 10, 50)
api.shot("starter_mudkip")
api.tap("RIGHT", 10, 50)         -- 已在最右，不动
api.shot("starter_right_edge")

-- 回火稚鸡
api.tap("LEFT", 10, 50)
api.shot("starter_torchic_back")

-- A：确认框（决定选这只宝可梦吗？ 是/否）
api.tap("A", 10, 80)
api.shot("confirm_yesno")
api.tap("DOWN", 10, 40)
api.shot("confirm_no")

-- B：取消 → 回选择画面（清旧 label 重绘）
api.tap("B", 10, 70)
api.shot("starter_after_cancel")

return api.S
