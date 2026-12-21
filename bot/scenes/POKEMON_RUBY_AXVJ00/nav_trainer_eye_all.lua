-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档121: `COUNT=69`（0..55 普通训练家，56..68 道馆馆主与四天王冠军）；默认存档 `all_nav_te.sav` 为 69/69 全解锁。
-- ============================================================================
-- nav_trainer_eye_all.lua — 领航员·训练家之眼全列表逐项下拉 + 逐个点开
--
-- 【到达目标】野外 → START → 第 4 项「领航员」→ A → 主菜单
--   → DOWN ×2 到第 3 项「训练家之眼」→ A → 列表
--   → 从第 1 项起逐项 DOWN（每次截图列表选中态）
--   → 每项 A 进详情（截图红条标题/左栏地点统计/三块说明）→ B 返回列表（截图残留）
--   → 直到列表末端（69 项；再 DOWN 确认触底）
--
-- 【为什么必须做这个场景】
--   训练家之眼列表由 FormatListLine/ListRedraw/DetailEnter 等补丁拼接，
--   每项职业/名字长度、地点名长短、说明文字行数各不相同；之前只点开过
--   顶项。实际使用中已发现替换/残留 BUG，必须逐项下拉并逐个点开核对。
--
-- 【存档】all_nav_te.sav（all 存档副本，2026-12-21 训练家之眼 69/69 全解锁，SHA d17b1920…）
-- 【观察点】每项列表选中态、详情红条标题/左栏/正文、返回列表后是否残墨。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

-- 全列表共 69 项（0..55 普通训练家，56..68 道馆馆主/四天王+冠军）
local COUNT = 69

L.preamble(api)
api.shot("overworld")

L.open_menu_at(api, L.MENU.NAV)
api.shot("nav_menu_on_item")
api.tap("A", 4, 90)
api.burst("nav_boot_f", 16, 8)
api.wait(60)
api.shot("nav_home")

api.tap("DOWN", 4, 20)
api.tap("DOWN", 4, 20)
api.shot("nav_on_trainer")
api.tap("A", 4, 90)
api.burst("te_enter_f", 12, 8)
api.wait(40)
api.shot("te_list_00")

for i = 0, COUNT - 1 do
    if i > 0 then
        -- 翻页边界（每 8 项一页）：连拍滚动过渡帧，检查旧行/新行切换无空白/残字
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

-- 触底确认：再 DOWN 一次仍停在最后一项
api.tap("DOWN", 4, 30)
api.shot("te_list_end_again")
api.tap("UP", 4, 30)
api.shot("te_list_up_from_end")

return api.S
