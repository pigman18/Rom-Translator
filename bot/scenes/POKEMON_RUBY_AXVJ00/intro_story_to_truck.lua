-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档114: 空档（131072B 全 FF）从标题开新游戏逐页采集到搬家卡车，59 帧/侧；到达卡车用 `await 0x7F60` 硬闸门，`truck` 帧由 B 关闭纸箱对白后拍摄。
-- ============================================================================
-- intro_story_to_truck.lua — 新游戏开场剧情逐页采集（标题 → 进入搬家卡车）
--
-- 空存档（saves/intro_story_to_truck.sav，128KB 全 FF）从标题开新游戏：
--   title/mainmenu → newgame → 小田卷博士开场白逐页（每页等 110 帧待打完再拍）
--   → 性别（A 选男）→ 姓名列表（A 选「自己决定」进键盘）→ 键盘连按 A 输入
--   默认字并确认 → 博士后续对白 → await DISPCNT=0x7F60（野外/卡车）→ truck。
--
-- 用法（四 ROM 对比时 --translated 分别指向各版本，origin 固定日版）：
--   python bot/run.py POKEMON_RUBY_AXVJ00 intro_story_to_truck
--   python bot/run.py POKEMON_RUBY_AXVJ00 intro_story_to_truck \
--     --translated "roms/translated/宝可梦红宝石美版汉化.gba"
--   python bot/run.py POKEMON_RUBY_AXVJ00 intro_story_to_truck \
--     --translated "roms/translated/红宝石日版汉化0.6.gba"
--
-- 说明：故事对白页数因版本译文/分页可能不同，故固定连拍 55 页，页与页间隔
-- 110 帧保证文字打印完成（不抢按 A，避免按成「显示全文」吞页）；到达卡车后
-- 多余的 A 在卡车内部无副作用。末尾 await DISPCNT=0x7F60 硬闸门确认已进入
-- 卡车/野外场景（对白画面为 0x1340，取名键盘为 0x1F40）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

api.await{ dispcnt = 0x1741, bg0 = 0x180B, timeout = 8000, tag = "title" }
api.shot("title")
api.tap("A", 20, 50)
api.await{ dispcnt = 0x3140, bg0 = 0x1F08, timeout = 8000, tag = "mainmenu" }
api.shot("mainmenu")
api.tap("A", 20, 90)
api.shot("newgame")

for i = 1, 55 do
    api.tap("A", 4, 110)
    api.shot(string.format("story%02d", i))
end

api.await{ dispcnt = 0x7F60, timeout = 12000, tag = "truck" }
api.tap("B", 4, 60)
api.wait(90)
api.shot("truck")

return api.S
