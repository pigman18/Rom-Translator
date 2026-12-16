-- ============================================================================
-- _probe_berry_blend_play.lua — all 存档（Lilycove 大厅树果搅拌机前）
--   树果具体搅拌场景：选果决定 → 开始搅拌（QTE 不按键，纯等待）→ 排行榜 →
--   混合结果 → 宝可方块完成提示（乱飘修复验收，含停留帧）→ 后续提示/退出。
--
-- 存档：all_berry_blender.sav（同 _probe_berry_blender；13:4 (18,10)，
--   面向树果搅拌机，树果口袋 No01..No43 共 43 种）。
-- 关键验收：translated 帧 bb_play_made / bb_play_made_hold 与 origin 同状态；
--   画面背景不漂移、完成提示中文完整、BerryBlenderData 后续字段不被文本写坏。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("bb_play_start")
api.wait(60)

-- ① 面向树果搅拌机按 A → 是/否询问 → 6 条引导提示
api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.wait(45)
for i = 1, 6 do
    api.tap("A", 5, 70)
    api.wait(30)
end
api.shot("bb_play_prompt")

-- ② 打开树果选择背包 → A 打开操作菜单 → 默认「决定」确认 No01
api.tap("A", 5, 90)
api.wait(60)
api.shot("bb_play_bag")
api.tap("A", 5, 60)
api.wait(45)
api.shot("bb_play_menu")
api.tap("A", 5, 90)
api.wait(60)
api.shot("bb_play_launch")
api.burst("bb_play_intro_f", 10, 12)

-- ③ QTE：不按任何键，等待出结果（排行榜页会静止等待 A）
api.wait(300)
api.shot("bb_play_qte_start")
api.wait(1200)
api.shot("bb_play_qte_mid")
api.wait(2000)
api.shot("bb_play_ranking")

-- ④ 排行榜 → 混合结果 → 宝可方块完成提示
api.tap("A", 5, 60)
api.wait(60)
api.shot("bb_play_results")
api.tap("A", 5, 60)
api.wait(60)
api.shot("bb_play_made")
-- 停留 180 帧后复查：修复后此页不随帧漂移，字段保持正常
api.wait(180)
api.shot("bb_play_made_hold")

-- ⑤ 完成提示按 A 继续 → 后续询问界面 → B 选「否」退出
api.tap("A", 5, 60)
api.wait(240)
api.shot("bb_play_next")
api.wait(300)
api.shot("bb_play_next_hold")
api.tap("B", 5, 60)
api.wait(240)
api.shot("bb_play_exit")
api.wait(300)
api.shot("bb_play_end")

return api.S
