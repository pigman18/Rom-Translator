-- naming_keyboard.lua — 新游戏 → 命名键盘，SELECT 轮换三套布局逐帧验收
-- 存档：naming_keyboard.sav（空档，复制自 Ruby intro_story_to_truck.sav / Sapphire blank_128k.bin）
-- 稳定法（实测 2026-12-13）：
--   · 开场对话 / 性别问句 / 性别确认 / 名字列表 的 DISPCNT 都是 0x1340；
--   · 命名键盘 = DISPCNT 0x1F40 / BG0 0x1F00。
--   用 tap_if_menu(0x1340,"A") 反复推进：只在 0x1340 按 A，进入键盘(0x1F40)
--   后自动跳过 —— 不打字、不过冲退出，对 settle 漂移完全鲁棒。
-- 键盘具体按键内容不汉化，仅取证页签标签 / 右侧按钮 / 底部提示。
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

api.await{ dispcnt = 0x1741, bg0 = 0x180B, timeout = 8000, tag = "title" }
api.shot("p0_title")
api.tap("A", 20, 50)
api.await{ dispcnt = 0x3140, bg0 = 0x1F08, timeout = 8000, tag = "mainmenu" }
api.shot("p1_mainmenu")
api.tap("A", 20, 90)

-- 推进到命名键盘：只在 0x1340 按 A，进入 0x1F40 后自动停
for i = 1, 32 do
    api.tap_if_menu(0x1340, "A", 10, 80)
end
api.await{ dispcnt = 0x1F40, bg0 = 0x1F00, timeout = 2000, tag = "keyboard" }
api.wait(90)                       -- 等翻页/光标动画结束，取静止帧
api.shot("p2_keyboard_1")

-- SELECT 轮换三套键盘布局，逐态取证（含五件套 dump）
api.tap("SELECT", 4, 30)
api.wait(90)
api.shot("p3_keyboard_2")
api.tap("SELECT", 4, 30)
api.wait(90)
api.shot("p4_keyboard_3")
api.tap("SELECT", 4, 30)
api.wait(90)
api.shot("p5_keyboard_1_again")

-- 三态页签已采（p2~p5）。现在采「选中效果」：
-- COLUMN_COUNT=19，功能列=col18；row0 かな/SELECT、row1 もどる、row2 おわる。
for i = 1, 18 do
    api.tap("RIGHT", 3, 12)
end
api.wait(60)
api.burst("p6_kana_pulse", 8, 2)     -- row0 かな 脉冲（连拍看描边亮暗）
api.shot("p6_sel_kana")
api.tap("SELECT", 3, 20)             -- 功能列上按 SELECT 切页
api.wait(90)
api.shot("p7_sel_kana_page")
api.tap("DOWN", 3, 15)
api.wait(60)
api.burst("p8_modoru_pulse", 8, 2)   -- row1 もどる 脉冲
api.shot("p8_sel_modoru")
api.tap("DOWN", 3, 15)
api.wait(60)
api.burst("p9_owaru_pulse", 8, 2)    -- row2 おわる 脉冲
api.shot("p9_sel_owaru")

return api.S
