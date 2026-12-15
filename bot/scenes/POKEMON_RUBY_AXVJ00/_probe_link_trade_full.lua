-- ============================================================================
-- _probe_link_trade_full.lua — 双实例 Trade Center：确认页之后继续推进
--
-- 前置与 _probe_link_trade10 一致：到「选宠总览」→ 菜单「拿去交换」→确认页。
-- 本场景从确认页开始：拍摘要稳定帧后按 A 确认「是」，连续采集后续页面
-- （通信待机/交换动画/完成提示等），并用周期性 A 推进对话，最后落到结束。
-- 用法：python scripts/link/run_link.py --scene _probe_link_trade_full --timeout 1200
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)

api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

for _ = 1, 16 do
    api.tap("A", 5, 55)
end
api.wait(120)

api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.tap("A", 6, 40)

for _ = 1, 40 do
    api.wait(120)
end
api.tap("A", 5, 120)
api.wait(180)
api.tap("UP", 5, 120)
api.tap("A", 5, 60)

-- 等摘要/确认框完全稳定
api.wait(1500)
api.shot("full_summary")

-- 确认「是」
api.tap("A", 5, 60)
api.shot("full_yes")

-- 交换流程前段：定时抓帧
for i = 1, 30 do
    api.wait(30)
    if i % 3 == 0 then
        api.shot(string.format("full_w%02d", i))
    end
end
api.shot("full_after_wait")

-- 后续提示：周期性 A 推进
for i = 1, 24 do
    api.tap("A", 5, 60)
    if i % 2 == 0 then
        api.shot(string.format("full_a%02d", i))
    end
end
api.shot("full_end")
return api.S
