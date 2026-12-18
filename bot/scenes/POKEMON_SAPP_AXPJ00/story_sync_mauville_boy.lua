-- ============================================================================
-- story_sync_mauville_boy.lua — 蓝宝石剧情全量同步验收：MauvilleCity (0:2)
--
-- NPC：商店门口右侧的男孩（OBJ_EVENT_GFX_BOY_3，脚本调用
-- MauvilleCity_Text_NurseHurtMonBackToHealth）。
-- 本轮从美版蓝宝石汉化同步到日版蓝宝石「剧情」缓存，显示 2 页新译文：
--   「你知道吗，进行宝可梦对战\n什么的很帅气的...\p但如果你的宝可梦受伤了，\n就得赶紧帮它恢复健康。」
-- 复用从 Ruby 场景复制的传送术存档 story_sync_pc_warp.sav（已登记），
-- warp 到 0:2 (24,16)，向右顶住男孩后按 A 逐段推进。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("sap_boy_start")

api.warp{ map = "0:2", x = 24, y = 16, mon = 1 }
api.wait(60)
api.shot("sap_boy_landed")
api.burst("sap_boy_enter_f", 14, 8)

api.roam{ seq = { "RIGHT" }, steps = 12 }
for i = 1, 4 do api.tap("RIGHT", 5, 14) end
api.shot("sap_boy_bump")
for i = 1, 12 do
    api.tap("A", 5, 24)
    api.burst(string.format("sap_boy_a%d_f", i), 4, 5)
    api.shot(string.format("sap_boy_a%d", i))
end

for i = 1, 6 do
    api.tap("A", 5, 45)
    api.burst(string.format("sap_boy_dlg%d_f", i), 6, 6)
    api.shot(string.format("sap_boy_dlg%d", i))
end
api.tap("B", 4, 30)
api.shot("sap_boy_end")

return api.S
