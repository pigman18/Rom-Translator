-- ============================================================================
-- learn_hm01_cut.lua — 学习秘传技 HM01「居合斩」混排状态贴图修复场景
-- 存档：main_save_hof.sav（用户主存档副本；TM/HM 口袋槽位 11=TM50，
--       12=HM01，与用户截图一致）
-- 流程：背包 → RIGHT×2 招式学习器口袋 → DOWN×12 选 HM01 居合斩 → A 子菜单
--       → A 使用 → A 提示页 ×2 → A 进入「要让哪只宝可梦学习？」队伍列表。
-- 重点验收：同屏同时出现 0x8C 可以学习（ODDISH）、0x9A 不能学习、
--           0xA8 已经学会（蛇纹熊/梦歌仙人掌）时，三组状态 tile 不再重叠，
--           且 0xA8 下排不越界写入 BG2 screen map（修复前顶部花屏）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")

local function body(api)
    local tm_down = 12

    api.shot("cut_bag_open")
    api.tap("RIGHT", 4, 40)       -- items -> balls
    api.tap("RIGHT", 4, 40)       -- balls -> TMs
    for _ = 1, tm_down do api.tap("DOWN", 4, 20) end
    api.shot("cut_tm_selected")

    api.tap("A", 4, 50)           -- item submenu
    api.shot("cut_tm_sub")
    api.tap("A", 4, 60)           -- 使用
    api.shot("cut_tm_use")
    api.tap("A", 4, 50)
    api.shot("cut_tm_page1")
    api.tap("A", 4, 50)
    api.shot("cut_tm_page2")
    api.tap("A", 4, 60)           -- 是 → 队伍列表
    api.shot("cut_learn_party")
end

return L.make_scene(L.MENU.BAG, "learn_hm01_cut", body)
