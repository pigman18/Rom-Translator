-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档119: 默认存档 `contest_all_allowed.sav`；31 对帧，键帧 18 主菜单、28–31 说明子菜单，用于验证窗口收窄。
-- ============================================================================
-- contest_multichoice.lua — 华丽大赛大厅 multichoice 菜单宽度验收
--
-- 存档：contest_all_allowed.sav（all 存档派生，Lilycove 大厅 13:4 (6,4)）
-- 目的：覆盖主菜单（参加/信息/取消）与「信息」子菜单（何为华丽大赛？/
--   华丽大赛类别/级别/取消）的窗口宽度与文字显示；用全 3 行/4 行逐帧截图
--   验证 12px 中文下 multichoice 窗口不越界。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.wait(60)
api.burst("cm_idle_f", 8, 8)
api.shot("cm_idle")

-- 面向上方报名台按 A → 主菜单（参加/听说明/取消）
api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.wait(45)
api.burst("cm_main_f", 8, 8)
api.shot("cm_main")

-- 移到第 2 项「听说明」→ A → 说明子菜单
api.tap("DOWN", 5, 25)
api.shot("cm_main_sel")
api.tap("A", 5, 60)
api.wait(45)
api.burst("cm_info_f", 8, 8)
api.shot("cm_info")
api.tap("DOWN", 4, 20)
api.shot("cm_info2")
api.tap("DOWN", 4, 20)
api.shot("cm_info3")
api.tap("DOWN", 4, 20)
api.shot("cm_info4")

return api.S
