-- ============================================================================
-- pc_ui_images.lua — PC 盒子「非文字图片」盘点/验收场景
--
-- 目的：把 PC 存取系统的所有带预渲染字/图的界面走一遍，给 BG tile / sprite
--       分类和逐帧验收取证：
--   1) 电脑选机菜单、连接/载入消息、存取主菜单（动态文字，作对照）
--   2) 寄存模式盒子界面：左上「ポケモンデータ」标题、右上「ボックスをとじる」、
--      底部「もどる」按钮，以及盒子框、墙纸、图标
--   3) 盒子切换（LEFT 到行首后再 LEFT）
--   4) 整理盒子（移动）模式：底部动作按钮条
--
-- 存档：pcbox_user_10-5_10-2.sav（Mauville 中心 1F，10:5，站在 PC 前 10:2）
-- 说明：本场景只读画面取证，不做内存写、不 warp。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("p0_start")

-- A：打开电脑选机菜单
api.tap("A", 6, 50)
api.burst("p1_pcmenu_f", 12, 8)
api.shot("p1_pcmenu")            -- 真由美的电脑 / ... / 关闭电源（动态文字）

-- A：选第一台电脑 → 连接消息
api.tap("A", 6, 70)
api.burst("p2_connect_f", 18, 6)
api.shot("p2_connect")

-- A：调出寄放系统消息
api.tap("A", 6, 60)
api.shot("p3_loaded")

-- A：四项主菜单（取出 / 寄存 / 整理盒子 / 再见）
api.tap("A", 6, 60)
api.burst("p4_main_f", 10, 8)
api.shot("p4_main")

-- A：取出（队伍满 → 提示）
api.tap("A", 6, 60)
api.burst("p5_partyfull_f", 12, 4)
api.shot("p5_partyfull")

-- A 回主菜单，DOWN 到「寄存宝可梦」
api.tap("A", 6, 50)
api.tap("DOWN", 4, 20)
api.shot("p6_deposit_cursor")

-- A：淡出 → 寄存模式盒子
api.tap("A", 6, 140)
api.burst("p7_fade_f", 24, 6)
api.shot("p7_box_deposit")       -- 目标：左上标题 / 右上关闭 / 底部返回

-- 移动光标到有宝可梦的格子，刷新左面板
for i = 1, 2 do
    api.tap("RIGHT", 2, 24)
    api.shot(string.format("p8_right%d", i))
end
api.tap("DOWN", 2, 24)
api.shot("p8_down1")
api.tap("DOWN", 2, 24)
api.shot("p8_down2")

-- 回到行首；盒子切换用 L/R（LEFT/RIGHT 只移动光标，不切盒）
for _ = 1, 4 do api.tap("LEFT", 2, 12) end
api.shot("p9_col0")
api.tap("R", 4, 40)
api.burst("p9_box_switch_f", 24, 6)
api.shot("p9_box_switch")
api.wait(60)
api.shot("p9_box_switch_settle")

-- B：关闭盒子 → 确认框「要继续操作电脑吗?」（默认光标在「是」）
api.tap("B", 6, 80)
api.burst("p10_close_f", 16, 6)
api.shot("p10_close_dialog")

-- 选「否」→ 退出盒子，回存取主菜单（光标停在「寄存」）
api.tap("DOWN", 4, 16)
api.shot("p10_dialog_no")
api.tap("A", 6, 80)
api.burst("p11_main_return_f", 12, 8)
api.shot("p11_main_menu")

-- 主菜单从「寄存」DOWN 一格 →「整理盒子」
api.tap("DOWN", 4, 20)
api.shot("p11_move_cursor")

-- A：淡出 → 整理盒子（移动）模式
api.tap("A", 6, 140)
api.burst("p12_move_fade_f", 24, 6)
api.shot("p12_box_move")         -- 移动模式的盒子 + 底部动作按钮

-- A 选一只 → 移动/放下/取消 一组按钮
api.tap("A", 6, 50)
api.burst("p13_action_f", 16, 6)
api.shot("p13_action")

-- A 确认「移动」→ 盒子选择弹窗（ボックスN 计数）
api.tap("A", 6, 60)
api.burst("p13_popup_f", 16, 6)
api.shot("p13_box_popup")

-- B 取消弹窗 / B 取消选择 / B 退出移动模式（可能再出确认框）
api.tap("B", 6, 50)
api.shot("p14_cancel_popup")
api.tap("B", 6, 50)
api.shot("p14_cancel_pick")
api.tap("B", 6, 80)
api.burst("p15_exit_move_f", 16, 6)
api.shot("p15_exit_move")
api.tap("DOWN", 4, 16)
api.tap("A", 6, 80)
api.burst("p16_exit_storage_f", 16, 6)
api.shot("p16_exit_storage")

return api.S
