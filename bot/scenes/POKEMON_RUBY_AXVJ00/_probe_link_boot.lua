-- ============================================================================
-- _probe_link_boot.lua — 双实例 link harness 最小自检
--
-- 只用 preamble 读档 + prove + 两张 shot；验证：
--   1) 两个核的 _link_entry 标题识别/输出目录拆分；
--   2) 两个核都能读档/跑 bot.lua；
--   3) link 版 mGBA 能同时载入两个游戏。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("lb_boot")
api.wait(120)
api.shot("lb_boot2")

return api.S
