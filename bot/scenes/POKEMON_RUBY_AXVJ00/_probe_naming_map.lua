-- _probe_naming_map.lua — 逐步映射：主菜单后连续 A，逐帧记录 DISPCNT/画面
-- 目的：确定 16 次 A 之后每一步落在 性别问句/性别确认/名字列表/命名键盘 的哪一格，
--       以便用稳定步数+await 进入键盘三态。每步 shot 带五件套 dump。
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

api.await{ dispcnt = 0x1741, bg0 = 0x180B, timeout = 8000, tag = "title" }
api.shot("title")
api.tap("A", 20, 50)
api.await{ dispcnt = 0x3140, bg0 = 0x1F08, timeout = 8000, tag = "mainmenu" }
api.shot("mainmenu")
api.tap("A", 20, 90)

-- 16 次推进到性别附近，然后逐步 A + 截图（1..26）
for i = 1, 16 do
    api.tap("A", 10, 70)
end
api.shot("s16")
for i = 17, 26 do
    api.tap("A", 10, 70)
    api.shot(string.format("s%02d", i))
end

return api.S
