-- ============================================================================
-- _probe_union_room.lua — Mauville 中心 2F 右侧 Teala：Record Corner
--
-- 文件名沿用历史（曾误标 Union Room；Ruby AXVJ 无 Union Room）。
-- 地图 10:6；右 Teala (10,2) 脚本 1A41FB = Record Corner。
-- 玩家 warp 到 (8,8)，RIGHT 2 / UP 4 到 (10,4)，面朝上对话 → YES。
-- JP/CN 都跑，检查 Record Corner 界面与固定标签。
-- 存档 pc_warp.sav。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("ur_start")

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(150)
api.shot("ur_enter")
api.burst("ur_enter_f", 12, 8)

api.roam{ seq = { "RIGHT" }, steps = 2 }
api.roam{ seq = { "UP" }, steps = 4 }
api.shot("ur_pos")
api.tap("UP", 4, 12)
api.talk{ timeout = 180, soft = false }
api.shot("ur_talk")
api.burst("ur_talk_f", 16, 6)

-- YES
api.tap("A", 5, 60)
api.shot("ur_yes1")
api.wait(90)
api.shot("ur_yes2")
api.burst("ur_yes_f", 40, 6)
api.shot("ur_after")
api.wait(180)
api.shot("ur_after2")
api.burst("ur_after2_f", 30, 6)
api.shot("ur_end")

return api.S
