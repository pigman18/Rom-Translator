-- ============================================================================
-- story_sync_school.lua — 全量剧情同步验收：卡那兹市宝可梦学校 (map=11:4)
--
-- NPC：OBJ 3 LASS @ (10,8) MOVEMENT_TYPE_FACE_UP，
--      script → RustboroCity_PokemonSchool_Text_ConfusedPokemonAttacksItself
--      （US 全量同步条目，日版 JP 原文「こんらんした ポケモンは…」）。
--
-- 到达：直接 warp 到 11:4 (10,7)，避免在野外漫游触发遇敌；
--      使用已登记 pc_warp.sav（队伍含传送术），不修改场景/存档。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("story_school_start")
api.warp{ map = "11:4", x = 10, y = 7, mon = 1 }
api.wait(60)
api.shot("story_school_landed")
api.burst("story_school_enter_f", 12, 6)

-- 面向下方女学生后按 A；连拍覆盖逐字打印与首次开框
api.tap("DOWN", 3, 14)
api.shot("story_school_turn")
api.tap("A", 5, 24)
api.burst("story_school_open_f", 10, 5)
api.shot("story_school_open")

-- 逐段推进多页文本
for i = 1, 12 do
    api.tap("A", 5, 45)
    api.burst(string.format("story_school_dlg%d_f", i), 6, 5)
    api.shot(string.format("story_school_dlg%d", i))
end

api.tap("B", 4, 25)
api.shot("story_school_end")

return api.S
