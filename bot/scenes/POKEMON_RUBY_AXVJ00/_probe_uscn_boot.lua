-- ============================================================================
-- _probe_uscn_boot.lua — 【临时探针】美版汉化 ROM + 美版存档的开机落点
-- 只用盲步骤（tap/wait/shot/burst），不依赖日版运行时地址。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.boot_and_load(api)
api.wait(60)
api.shot("usb_00_after_load")
api.burst("usb_after_f", 8, 30)
api.shot("usb_01_settled")

return api.S
