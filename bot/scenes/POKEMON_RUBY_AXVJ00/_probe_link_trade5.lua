-- ============================================================================
-- _probe_link_trade5.lua — 双实例 Trade Center：进房 → 踩座椅触发点
--
-- 2026-12-14 实测修正（两处根因）：
--
-- ① 2F 柜台选错：map 10:6 的 MauvilleCity_PokemonCenter_2F 有三个柜台
--    (4,2)=Cable Club COLOSSEUM、(7,2)=Trade Center、(10,2)=Record Corner。
--    走 (4,4) 对话会进 25:24 Single Battle Colosseum（实测 run5 落点 25:24）。
--    Trade Center 柜台是 (7,2)，玩家站 (7,4)。
--    路径 (8,8)→LEFT(7,8)→UP(7,4)：第 7 行 x=3/x=8 是 0666 墙，x=7 列全通；
--    唯一障碍是 (6,7) 的 WANDER_LEFT_AND_RIGHT 少年 NPC（x5~7 徘徊），
--    用多轮 roam UP 兜住（被挡时下一轮 NPC 多半已走开）。
--
-- ② 房间 25:25 落点不定：(5,8) 或 (6,8) 取决于 link 槽位（实测 origin 两次
--    分别落在 (5,8)/(6,8)）。所以不能写死 x 坐标：
--    先用 roam UP 撞第 5 行桌椅墙（0614/0615，碰撞=1）自然停在 y=6，
--    再按侧横移到 x=4 / x=7，最后 UP 踩上 coord_event 触发点 (4,5)/(7,5)。
--    踩上后脚本自动显示「Please wait...」，双方同步到 0x82 后进 trade 画面。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("l5_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.burst("l5_enter_f", 10, 8)
api.shot("l5_enter")

-- 2F：绕开 (6,7) 徘徊少年，走 x=9 列到 (7,4) 对 Trade Center 柜台 (7,2) 按 A
-- （(4,2) 是 Cable Club 对战柜台，会进 25:24 Colosseum，勿用）
-- 逐格核对 map.bin（14×9，bits10-11=碰撞）：
--   (8,8) 行8 x9=3202 通 → (9,8)
--   行7 x9=3226 通、行6 x9=3202 通、行5 x9=3267 通、行4 x9=065F 墙 ⇒ UP 停在 (9,5)
--   行5 x8=3202 / x7=3225 通 → LEFT 到 (7,5)
--   行4 x7=326B 通 ⇒ UP 到 (7,4)，面朝上对柜台 (7,2)
-- 第 7 行完全不经过，少年 NPC 挡不到。
api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

-- 对话 → YES → 保存（多按几次兜住两次存档确认）
for i = 1, 16 do
    api.tap("A", 5, 55)
    api.shot(string.format("l5_p%02d", i))
end

-- 进 25:25 后按红线走（逐格核对 map.bin）：
--   入口只有 (5,8)/(6,8) 两格；向上 2 格到 y=6（y=5 的 x5/x6 是桌椅 0614/0615 墙）；
--   沿 y=6 横移到 x4（origin）/ x7（translated）；再向上踩 coord_event 触发点
--   (4,5)=3213 / (7,5)=3216。落点 x 由 link 槽位决定、每轮可能不同，
--   所以横移用 walk 按目标格走，不写死步数。
api.shot("l5_room")
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.tap("A", 6, 40)
api.shot("l5_seat")

-- 踩上触发点后：等待双方同步（期间只拍不按，B=取消）
for i = 1, 60 do
    api.wait(120)
    if i % 4 == 0 then api.shot(string.format("l5_w%02d", i)) end
end
api.shot("l5_end")
return api.S
