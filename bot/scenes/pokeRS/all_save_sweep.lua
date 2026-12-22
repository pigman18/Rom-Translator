-- ============================================================================
-- all_save_sweep.lua — all 存档公共场景合并（dex_search + dex_list_5char +
--                     nav_trainer_eye_all）
--
-- 默认存档：两版 all 存档（Ruby all_nav_te.sav / Sapphire dex_search.sav，
-- 内容 SHA d17b1920…，全国图鉴 386/386、训练家之眼 69/69）。
-- 顺序：图鉴搜索 → 图鉴列表五字名 → 领航员训练家之眼全 69 项。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local api = L.new()

local function body_search(api)
    api.shot("dex_open")
    api.tap("SELECT", 4, 60)
    api.shot("search_top")
    api.tap("RIGHT", 4, 25)
    api.shot("search_top_switch")
    api.tap("RIGHT", 4, 25)
    api.shot("search_top_back")
    api.tap("LEFT", 4, 25)
    api.tap("LEFT", 4, 25)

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

    api.tap("DOWN", 4, 25)
    api.shot("menu_color")
    api.tap("A", 4, 50)
    api.shot("color_open")
    for i = 1, 10 do
        api.tap("DOWN", 4, 20)
        api.shot(string.format("color_dn%02d", i))
    end
    api.tap("B", 4, 35)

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

    api.tap("DOWN", 4, 25)
    api.shot("menu_order")
    api.tap("A", 4, 50)
    api.shot("order_open")
    for i = 1, 5 do
        api.tap("DOWN", 4, 20)
        api.shot(string.format("order_dn%02d", i))
    end
    api.tap("B", 4, 35)

    api.tap("DOWN", 4, 25)
    api.shot("menu_mode")
    api.tap("A", 4, 50)
    api.shot("mode_open")
    api.tap("DOWN", 4, 25)
    api.shot("mode_dn01")
    api.tap("B", 4, 35)

    api.tap("DOWN", 4, 25)
    api.shot("menu_exec")
    api.tap("A", 4, 100)
    api.shot("search_result")
    api.tap("A", 4, 80)
    api.shot("search_results")
end

local function body_5char(api)
    api.wait(30)
    api.shot("dex_open")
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

L.preamble(api)
api.shot("all_save_start")

L.make_scene_part(api, L.MENU.DEX, "search",
    function() body_search(L.prefix_api(api, "search_")) end)

L.make_scene_part(api, L.MENU.DEX, "list",
    function() body_5char(L.prefix_api(api, "list_")) end)

-- 训练家之眼全列表（原 nav_trainer_eye_all）
local COUNT = 69
L.open_menu_at(api, L.MENU.NAV)
api.shot("te_nav_menu_on_item")
api.tap("A", 4, 90)
api.burst("te_nav_boot_f", 16, 8)
api.wait(60)
api.shot("te_nav_home")

api.tap("DOWN", 4, 20)
api.tap("DOWN", 4, 20)
api.shot("te_nav_on_trainer")
api.tap("A", 4, 90)
api.burst("te_enter_f", 12, 8)
api.wait(40)
api.shot("te_list_00")

for i = 0, COUNT - 1 do
    if i > 0 then
        if i % 8 == 0 then
            api.tap("DOWN", 4)
            api.burst(string.format("te_scroll_%02d_f", i), 10, 1)
            api.wait(12)
        else
            api.tap("DOWN", 4, 14)
        end
        api.shot(string.format("te_list_%02d", i))
    end
    api.tap("A", 4, 90)
    api.wait(30)
    api.shot(string.format("te_detail_%02d", i))
    api.tap("B", 4, 60)
    api.wait(20)
    api.shot(string.format("te_back_%02d", i))
end

api.tap("DOWN", 4, 30)
api.shot("te_list_end_again")
api.tap("UP", 4, 30)
api.shot("te_list_up_from_end")

L.exit_to_overworld(api, 5, "all_save_closed")
return api.S
