-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档127: 默认 `all_nav_te.sav`（Hoenn `dexMode=0`，386/386）；图鉴列表 DOWN×71 到 Hoenn No072，关键帧 004/005/012/019/026/027。
-- ============================================================================
-- dex_list_5char.lua — 图鉴列表五字中文名与右侧面板布局验收
--
-- 默认存档：all_nav_te.sav（用户 all 存档原样副本，dexMode=Hoenn，
--           386/386 已捕获；Hoenn #068..#076 同屏包含五字 No072 波士可多拉）。
-- 流程：系统菜单进图鉴列表 → DOWN 71 次把光标移到 Hoenn No072 →
--       截图五字行 → 上下移动/进入条目再返回，覆盖列表滚动与重绘。
-- 关注点：No072 波士可多拉五字完整显示，不压右边框；滚动/返回后无旧字残留。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")

local function body(api)
    api.wait(30)
    api.shot("dex_open")

    -- dexMode=Hoenn，光标从 No001 开始；71 次 DOWN 到 No072。
    for _ = 1, 71 do api.tap("DOWN", 2, 2) end
    api.wait(20)
    api.shot("dex_5char")
    api.burst("dex_5char_burst", 6, 4)

    api.tap("DOWN", 4, 16)
    api.shot("dex_5char_dn")
    api.burst("dex_5char_dn_burst", 6, 4)

    api.tap("UP", 4, 16)
    api.shot("dex_5char_back")
    api.burst("dex_5char_back_burst", 6, 4)

    api.tap("A", 4, 60)
    api.shot("dex_entry")
    api.tap("B", 4, 40)
    api.shot("dex_list_back")
end

return L.make_scene(L.MENU.DEX, "dex_list_5char", body)
