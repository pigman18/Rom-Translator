-- ============================================================================
-- learn_hm01_cut_adjust.lua — 来回调整梦歌仙人掌后学习 HM01「居合斩」
-- 存档：main_save_hof.sav（用户主存档副本；初始队伍：
--       ODDISH / 蘑蘑菇 / 蛋 / いひふへほ / 蛇纹熊 / 梦歌仙人掌）
-- 流程：START→宝可梦→选中底部梦歌仙人掌→排序→移到队长位→落子截图
--       →再次排序移回底部→落子截图（恢复原队伍顺序）
--       →退出回野外→START→背包→招式学习器口袋→DOWN×12 选 HM01 居合斩
--       →使用/确认→「要让哪只宝可梦学习？」队伍列表。
-- 重点验收：梦歌仙人掌在队长位与底行重绘后，学习居合斩列表中
--           底行「梦歌仙人掌」末字「掌」完整（不再缺下半 tile）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

local function enter_sort(api, tag)
    api.tap("A", 4, 45)                 -- 动作菜单：居合斩/查看能力/排序/携带物品/取消
    api.shot(tag .. "_menu")
    api.tap("DOWN", 4, 24)              -- 居合斩 → 查看能力
    api.tap("DOWN", 4, 24)              -- 查看能力 → 排序
    api.shot(tag .. "_sort")
    api.tap("A", 4, 45)                 -- 进入移动/排序模式
    api.shot(tag .. "_move_mode")
end

L.preamble(api)
api.shot("overworld_start")

-- 打开宝可梦队伍列表
L.open_menu_at(api, L.MENU.POKEMON)
api.shot("pokemon_on_item")
api.tap("A", 4, 60)
api.shot("party_initial")

-- 光标在队长（第 0 格）→ DOWN×5 到第 5 格「梦歌仙人掌」
for _ = 1, 5 do api.tap("DOWN", 4, 24) end
api.shot("cactus_selected")
enter_sort(api, "move_up")
-- 排序模式光标从第 5 格 UP×5 到队长位
for _ = 1, 5 do api.tap("UP", 4, 24) end
api.shot("move_up_dest")
api.tap("A", 4, 50)                     -- 落子：梦歌仙人掌变队长
api.wait(30)
api.shot("after_move_up")

-- 光标仍在梦歌仙人掌（现队长位）→ DOWN×5 移回底部
enter_sort(api, "move_down")
for _ = 1, 5 do api.tap("DOWN", 4, 24) end
api.shot("move_down_dest")
api.tap("A", 4, 50)                     -- 落子：移回第 5 格
api.wait(30)
api.shot("after_move_down")

-- 退出队伍/开始菜单回野外
for _ = 1, 4 do api.tap("B", 4, 45) end
api.shot("overworld_after_adjust")

-- 进入背包 → 招式学习器口袋 → HM01 居合斩（槽位 12）
-- 开始菜单会记忆上次选中的「宝可梦」(第 2 项)：先 UP 回图鉴，再 DOWN×2 到背包。
api.tap("START", 4, 60)
api.tap("UP", 4, 24)
api.tap("DOWN", 4, 24)
api.tap("DOWN", 4, 24)
api.shot("bag_on_item")
api.tap("A", 4, 60)
api.shot("bag_open")
api.tap("RIGHT", 4, 40)
api.tap("RIGHT", 4, 40)
for _ = 1, 12 do api.tap("DOWN", 4, 20) end
api.shot("cut_tm_selected")

api.tap("A", 4, 50)                     -- 子菜单
api.shot("cut_tm_sub")
api.tap("A", 4, 60)                     -- 使用
api.shot("cut_tm_use")
api.tap("A", 4, 50)                     -- 提示页 1
api.shot("cut_tm_page1")
api.tap("A", 4, 50)                     -- 确认页 2
api.shot("cut_tm_page2")
api.tap("A", 4, 60)                     -- 是 → 队伍列表
api.shot("cut_learn_party")

return api.S
