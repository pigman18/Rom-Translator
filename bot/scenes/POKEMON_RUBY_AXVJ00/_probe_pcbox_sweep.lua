-- ============================================================================
-- _probe_pcbox_sweep.lua — PC 盒子全格逐帧扫描（左面板右侧黑条验收）
--
-- 目的：盒子所有槽位逐格截图，检查左面板 name/level 行是否再把空白底 tile
--       铺到 col9..13（黑/灰条）。
-- 存档：pcbox_user_10-5_10-2.sav（Mauville PC 1F 10:2，盒子内有多种宝可梦）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("s0_start")

api.tap("A", 6, 50)
api.burst("s_pcmenu_f", 12, 8)
api.tap("A", 6, 50)
api.tap("A", 6, 50)
api.tap("A", 6, 60)
api.shot("s_main")

api.tap("A", 6, 60)
api.burst("s_partyfull_f", 12, 4)
api.shot("s_partyfull")
api.tap("A", 6, 50)
api.tap("DOWN", 4, 20)
api.shot("s_on_deposit")
api.tap("A", 6, 140)
api.burst("s_fade_f", 24, 6)
api.shot("s_box")

-- 盒子 5 列 × 6 行 = 30 格；RIGHT 在最右列会换到下一行（实测 PC 盒子行为）
for i = 1, 30 do
    api.shot(string.format("s_slot%02d", i))
    api.tap("RIGHT", 2, 18)
end

return api.S
