-- ============================================================================
-- _probe_link_trade.lua — 双实例 Cable Club · Trade Center（link trade）
--
-- 两侧同一份 pc_warp.sav（都有传送术与 6 只宝可梦），各自：
--   warp 10:6 → 中间柜台 (7,2) → YES → 保存 → 等待对方 → A 确认 → 交易界面。
-- 两实例时序不同步，所以等待段用「长 wait + 反复 A」覆盖；截图落在各自目录。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("lt_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.shot("lt_enter")
api.burst("lt_enter_f", 12, 8)

-- 中间柜台 (7,2)
api.roam{ seq = { "LEFT" }, steps = 1 }
api.roam{ seq = { "UP" }, steps = 4 }
api.shot("lt_pos")
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }
api.shot("lt_talk")
api.burst("lt_talk_f", 16, 6)

-- YES
api.tap("A", 5, 60)
api.shot("lt_yes1")
api.wait(120)
api.shot("lt_yes2")

-- 保存（脚本会写档，可能有 1~2 次确认）
for i = 1, 8 do
    api.tap("A", 5, 60)
    if i % 2 == 0 then api.shot(string.format("lt_save%d", i)) end
end

-- 等待另一侧：长等待 + 反复 A，直到进入交易界面
for i = 1, 60 do
    api.wait(60)
    api.tap("A", 5, 30)
    if i % 5 == 0 then
        api.shot(string.format("lt_wait%02d", i))
    end
end
api.shot("lt_after")
api.burst("lt_after_f", 20, 8)
api.shot("lt_end")

return api.S
