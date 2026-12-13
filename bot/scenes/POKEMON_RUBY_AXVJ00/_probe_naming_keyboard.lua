-- _probe_naming_keyboard.lua — 新游戏 → 性别 → 选「自己决定」→ 命名键盘
-- 存档：newgame_name_male.sav（空档，标题→主菜单→新游戏）
-- 目的：进入命名键盘（ひらがな/カタカナ/英字 三种布局），给非文本盘点取证。
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("p0_title")

api.tap("A", 20, 50)
api.shot("p1_mainmenu")
api.tap("A", 20, 90)
api.shot("p2_newgame")

-- 16 次 A 到性别问句
for i = 1, 16 do
    api.tap("A", 10, 70)
end
api.shot("p3_gender")
api.tap("A", 20, 90)

-- 名字候选列表：光标默认「自己决定」，直接 A
api.shot("p4_namelist")
api.tap("A", 20, 120)
api.burst("p5_keyboard_f", 16, 8)
api.shot("p5_keyboard")

-- 键盘上移动，覆盖不同行/页签（不确认）
for i = 1, 6 do
    api.tap("DOWN", 4, 24)
    api.shot(string.format("p6_kb_dn%d", i))
end
for i = 1, 6 do
    api.tap("RIGHT", 4, 24)
    api.shot(string.format("p7_kb_rt%d", i))
end

return api.S
