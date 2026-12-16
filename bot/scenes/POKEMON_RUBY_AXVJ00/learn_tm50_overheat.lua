-- ============================================================================
-- learn_tm50_overheat.lua — 学习普通技能 TM50「过热」正常对照场景
-- 存档：main_save_hof.sav（用户主存档副本；TM/HM 口袋槽位 11=TM50 过热，
--       12=HM01 居合斩，与用户截图一致）
-- 流程：背包 → RIGHT×2 招式学习器口袋 → DOWN×11 选 TM50 过热 → A 子菜单
--       → A 使用 → A 提示页 ×2 → A 进入「要让哪只宝可梦学习？」队伍列表
--       （全队不能学习过热，只有 0x9A 状态）；用于与 HM01 混排状态对照。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")

local function body(api)
    local tm_down = 11

    api.shot("overheat_bag_open")
    api.tap("RIGHT", 4, 40)       -- items -> balls
    api.tap("RIGHT", 4, 40)       -- balls -> TMs
    for _ = 1, tm_down do api.tap("DOWN", 4, 20) end
    api.shot("overheat_tm_selected")

    api.tap("A", 4, 50)           -- item submenu
    api.shot("overheat_tm_sub")
    api.tap("A", 4, 60)           -- 使用
    api.shot("overheat_tm_use")
    api.tap("A", 4, 50)
    api.shot("overheat_tm_page1")
    api.tap("A", 4, 50)
    api.shot("overheat_tm_page2")
    api.tap("A", 4, 60)           -- 是 → 队伍列表
    api.shot("overheat_learn_party")
end

return L.make_scene(L.MENU.BAG, "learn_tm50_overheat", body)
