-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档115: 图鉴列表 SELECT 搜索主界面，依次展开名字/颜色/属性/顺序/模式并执行搜索；默认存档 `all_nav_te.sav`，关键帧 004..064。
-- ============================================================================
-- dex_search.lua — 宝可梦图鉴搜索界面（START→图鉴→SELECT）
--
-- 空/任意野外存档 → 系统菜单「图鉴」→ A 进图鉴列表 → SELECT 打开搜索界面：
--   顶部 搜索 / 切换 / 返回；筛选行 名字 / 颜色 / 属性(双栏) / 顺序 / 模式 /
--   执行；底部为动态提示框。
-- 采集点：搜索主界面、每个筛选行的提示与选项列表（名字 10 项、颜色 11 项、
--   属性 18 项、顺序 6 项、模式 2 项），以及执行搜索后的结果页。
-- 默认存档：all_nav_te.sav（用户 all 存档原样副本，全国图鉴 386/386）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")

local function body(api)
    api.shot("dex_open")
    api.tap("SELECT", 4, 60)
    api.shot("search_top")
    api.tap("RIGHT", 4, 25)
    api.shot("search_top_switch")
    api.tap("RIGHT", 4, 25)
    api.shot("search_top_back")
    api.tap("LEFT", 4, 25)
    api.tap("LEFT", 4, 25)

    -- 进入筛选菜单：默认选中第 0 行「名字」
    api.tap("A", 4, 40)
    api.shot("menu_name")
    api.tap("A", 4, 50)
    api.shot("name_open")
    for i = 1, 9 do
        api.tap("DOWN", 4, 20)
        api.shot(string.format("name_dn%02d", i))
    end
    api.tap("B", 4, 35)
    api.shot("name_closed")

    -- 颜色
    api.tap("DOWN", 4, 25)
    api.shot("menu_color")
    api.tap("A", 4, 50)
    api.shot("color_open")
    for i = 1, 10 do
        api.tap("DOWN", 4, 20)
        api.shot(string.format("color_dn%02d", i))
    end
    api.tap("B", 4, 35)

    -- 属性（双栏；先拍左栏，再 RIGHT 右栏）
    api.tap("DOWN", 4, 25)
    api.shot("menu_type")
    api.tap("RIGHT", 4, 25)
    api.shot("menu_type2")
    api.tap("A", 4, 50)
    api.shot("type_open")
    for i = 1, 17 do
        api.tap("DOWN", 4, 18)
        api.shot(string.format("type_dn%02d", i))
    end
    api.tap("B", 4, 35)
    api.tap("LEFT", 4, 25)

    -- 顺序
    api.tap("DOWN", 4, 25)
    api.shot("menu_order")
    api.tap("A", 4, 50)
    api.shot("order_open")
    for i = 1, 5 do
        api.tap("DOWN", 4, 20)
        api.shot(string.format("order_dn%02d", i))
    end
    api.tap("B", 4, 35)

    -- 模式
    api.tap("DOWN", 4, 25)
    api.shot("menu_mode")
    api.tap("A", 4, 50)
    api.shot("mode_open")
    api.tap("DOWN", 4, 25)
    api.shot("mode_dn01")
    api.tap("B", 4, 35)

    -- 执行搜索
    api.tap("DOWN", 4, 25)
    api.shot("menu_exec")
    api.tap("A", 4, 100)
    api.shot("search_result")
    api.tap("A", 4, 80)
    api.shot("search_results")
end

return L.make_scene(L.MENU.DEX, "dex_search", body)
