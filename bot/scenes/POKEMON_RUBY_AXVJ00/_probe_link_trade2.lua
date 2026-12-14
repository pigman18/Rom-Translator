-- ============================================================================
-- _probe_link_trade2.lua — 双实例 Trade Center：逐键推进取证
--
-- 与 _probe_link_trade 相同入口，但把「对话→YES→存档→等待」拆成
-- 单键 + 截图，用来确认状态机与 link 握手时机。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l2_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.burst("l2_enter_f", 10, 8)
api.shot("l2_enter")

api.roam{ seq = { "LEFT" }, steps = 1 }
api.roam{ seq = { "UP" }, steps = 4 }
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }
api.shot("l2_talk")

-- 对话逐页：每按一次 A 拍一张
for i = 1, 12 do
    api.tap("A", 5, 50)
    api.shot(string.format("l2_p%02d", i))
end

-- YES 之后可能保存（2 次确认），再等待对方
for i = 1, 40 do
    api.tap("A", 5, 60)
    api.wait(60)
    api.shot(string.format("l2_q%02d", i))
end

api.shot("l2_end")
return api.S
