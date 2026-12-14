-- ============================================================================
-- _probe_link_room.lua — Mauville 宝可梦中心 2F：Cable Club / Trade Center
--
-- 地图 10:6；三个 Teala：左(4,2)=Cable Club Colosseum 1A3EA6、
-- 中(7,2)=Trade Center 1A40CC、右(10,2)=Record Corner 1A41FB
-- （Ruby AXVJ 无 Union Room，旧注释误写）。玩家 warp 到 (8,8)，
-- 先走到中间柜台对话，采菜单/YES/存档提示；再退出去左侧 Cable Club 菜单。
-- 存档 pc_warp.sav（传送术）。
--
-- 2026-12-14 改：移动一律用 walk 绝对坐标（旧版 roam 按方向盲走，两侧时序差
-- 会走到不同柜台——实跑出现过 origin 在 Trade Center、translated 在 Colosseum）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("lk_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(150)
api.shot("lk_enter")
api.burst("lk_enter_f", 14, 8)

-- 中间柜台 (7,2)：绕开 (6,7) 的 NPC，走 (9,8) → (9,5) → (7,5) → (7,4)
api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.shot("lk_mid_pos")
api.tap("UP", 4, 12)
api.talk{ timeout = 180, soft = false }
api.shot("lk_mid_talk")
api.burst("lk_mid_talk_f", 20, 6)

-- YES/确认/无线检查
api.tap("A", 5, 60)
api.shot("lk_mid_yes1")
api.wait(90)
api.shot("lk_mid_yes2")
api.burst("lk_mid_yes_f", 30, 6)
api.shot("lk_mid_after")
api.tap("B", 4, 40)
api.shot("lk_mid_back")

-- 左柜台 (4,2)：从 (7,4) 下到 (7,5)，走到 (4,5)，再上到 (4,4)
api.walk("DOWN", 7, 5, 600, true)
api.walk("LEFT", 4, 5, 600, true)
api.walk("UP", 4, 4, 600, true)
api.shot("lk_left_pos")
api.tap("UP", 4, 12)
api.talk{ timeout = 180, soft = false }
api.shot("lk_left_talk")
api.burst("lk_left_talk_f", 20, 6)
api.tap("A", 5, 60)
api.shot("lk_left_menu")
api.burst("lk_left_menu_f", 20, 6)
api.tap("A", 5, 60)
api.shot("lk_left_enter")
api.wait(90)
api.shot("lk_left_enter2")
api.burst("lk_left_after_f", 24, 6)
api.shot("lk_left_end")

return api.S
