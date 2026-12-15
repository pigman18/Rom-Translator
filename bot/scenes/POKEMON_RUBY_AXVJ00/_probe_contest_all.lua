-- ============================================================================
-- _probe_contest_all.lua — all 存档 · Lilycove 华丽大赛大厅（Master 级）报名
--
-- 存档：contest_all_allowed.sav（由 all 存档派生：slot0 五项华丽大赛缎带设为 3，
--   其余 5 只仍为 0；位置 13:4 (6,4) 面向报名台）。
-- 目的：覆盖 Master 级报名对话 → 主菜单（参加/听说明/取消）→ 类别菜单 →
--   选宠界面（slot0 可以参加 + 其余 5 只不能参加）→ 确认 → 报名成功提示。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("ca_start")
api.wait(60)
api.burst("ca_idle_f", 10, 8)
api.shot("ca_idle")

-- ① 面向上方报名台按 A → 主菜单（参加/听说明/取消）
api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.wait(45)
api.burst("ca_menu_f", 8, 8)
api.shot("ca_menu")

-- ② 参加 → 类别菜单（帅气/美丽/可爱/聪明/强壮/取消）
api.tap("A", 5, 60)
api.wait(45)
api.burst("ca_cat_f", 8, 8)
api.shot("ca_category")

-- ③ 帅气大赛 → 过渡提示（要让哪只宝可梦参加呢?）→ 选择宝可梦
api.tap("A", 5, 60)
api.wait(120)
api.shot("ca_which_prompt")
api.tap("A", 5, 60)
api.wait(90)
api.burst("ca_mon_f", 16, 8)
api.shot("ca_mon")

-- ④ slot0 → 确认（是/否）
api.tap("A", 5, 70)
api.wait(50)
api.burst("ca_confirm_f", 8, 8)
api.shot("ca_confirm")

-- ⑤ 是 → 报名提示（号码 → 大赛马上开始）
api.tap("A", 5, 80)
api.wait(90)
api.burst("ca_reg_f", 12, 8)
api.shot("ca_reg")
api.wait(120)
api.shot("ca_reg2")
api.tap("A", 5, 80)
api.wait(90)
api.burst("ca_ready_f", 10, 8)
api.shot("ca_ready")

return api.S
