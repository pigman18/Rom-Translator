-- ============================================================================
-- newgame_sweep.lua — 空存档新游戏合并场景
-- 合并：intro_story_to_truck + newgame_name_male + naming_keyboard
--
-- 默认存档：全 FF 空档（Ruby intro_story_to_truck.sav / Sapphire
-- intro_story_to_truck.sav 或 blank_128k.bin，内容 SHA b5a41c3758）。
-- 流程：标题 → 主菜单 → 新游戏 → 开场对话 → 性别/名字列表 → 命名键盘
--       SELECT 三套布局与选中脉冲 → 确认（OK）→ 后续剧情 55 页 → 卡车 →
--       开始菜单 → 存档。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local api = L.new()

api.await{ dispcnt = 0x1741, bg0 = 0x180B, timeout = 8000, tag = "title" }
api.shot("ng_title")
api.tap("A", 20, 50)
api.await{ dispcnt = 0x3140, bg0 = 0x1F08, timeout = 8000, tag = "mainmenu" }
api.shot("ng_mainmenu")
api.tap("A", 20, 90)
api.shot("ng_newgame")

-- 开场对话前 20 页逐页截图（日版 origin 24 次 A、汉化版 20 次 A 进键盘；前 20 页两侧对齐）
for i = 1, 20 do
    api.tap("A", 10, 80)
    api.shot(string.format("ng_progress%02d", i))
end
-- origin 还差 4 次 A；用条件按键继续推进，进入 0x1F40 后自动跳过，避免在键盘上误按 A
for _ = 1, 8 do
    api.tap_if_menu(0x1340, "A", 10, 80)
end
api.await{ dispcnt = 0x1F40, bg0 = 0x1F00, timeout = 5000, tag = "keyboard" }
api.wait(90)
api.shot("p2_keyboard_1")

-- SELECT 轮换三套键盘布局
api.tap("SELECT", 4, 30)
api.wait(90)
api.shot("p3_keyboard_2")
api.tap("SELECT", 4, 30)
api.wait(90)
api.shot("p4_keyboard_3")
api.tap("SELECT", 4, 30)
api.wait(90)
api.shot("p5_keyboard_1_again")

-- 功能列选中效果：COLUMN_COUNT=19，功能列=col18；row0 かな / row1 もどる / row2 おわる
for i = 1, 18 do
    api.tap("RIGHT", 3, 12)
end
api.wait(60)
api.burst("p6_kana_pulse", 8, 2)
api.shot("p6_sel_kana")
api.tap("SELECT", 3, 20)
api.wait(90)
api.shot("p7_sel_kana_page")
api.tap("DOWN", 3, 15)
api.wait(60)
api.burst("p8_modoru_pulse", 8, 2)
api.shot("p8_sel_modoru")
api.tap("DOWN", 3, 15)
api.wait(60)
api.burst("p9_owaru_pulse", 8, 2)
api.shot("p9_sel_owaru")

-- 键入一个默认字符「あ」：光标在 row2/col18「おわる」→ 回 row0/col0 按 A → 回 OK 确认
for _ = 1, 2 do api.tap("UP", 3, 15) end
for _ = 1, 18 do api.tap("LEFT", 3, 12) end
api.wait(30)
api.tap("A", 4, 30)
api.wait(60)
api.shot("ng_typed")
for _ = 1, 18 do api.tap("RIGHT", 3, 12) end
for _ = 1, 2 do api.tap("DOWN", 3, 15) end
api.wait(30)
api.tap("A", 4, 60)
api.wait(300)
api.shot("ng_after_keyboard")
api.tap("A", 20, 60)
api.shot("ng_named")

-- 后续开场剧情逐页（60 页；到达卡车后多余 A 无副作用）
for i = 1, 60 do
    api.tap("A", 4, 110)
    api.shot(string.format("story%02d", i))
end

-- 卡车纸箱对白收尾（沿用 newgame_name_male 的 16 次 wait240+A，确保退出对话）
for _ = 1, 16 do
    api.wait(240)
    api.tap("A", 10, 60)
end
api.shot("ng_truck")

-- 开始菜单 → 存档
api.tap("START", 20, 90)
api.shot("ng_menu")
api.tap("DOWN", 20, 50)
api.shot("ng_menu_2")
api.tap("DOWN", 20, 50)
api.shot("ng_menu_save")
api.tap("A", 20, 100)
api.shot("ng_save_prompt")
api.tap("A", 20, 100)
api.shot("ng_save_done")

return api.S
