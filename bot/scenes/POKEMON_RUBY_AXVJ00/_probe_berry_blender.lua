-- ============================================================================
-- _probe_berry_blender.lua — all 存档（Lilycove 大厅树果搅拌机前）报名 + 全 43 树果标签
--
-- 存档：all_berry_blender.sav（2026-12-16 01:30 用户 all 存档复制；13:4 (18,10)，
--   面向树果搅拌机 NPC/设备，树果口袋含 No01..No43 共 43 种）。
-- 覆盖：搅拌机对话 → 树果选择背包 → 弹出操作菜单（决定/查看标签/取消）→
--   查看标签（No01..No43 连续 DOWN 全量）→ 底部边界 → UP 回 No42 → B 返回背包。
-- 每只树果 shot 带 ram.bin：gSpecialVar_ItemId(0x0203825C) 用于逐帧核对对应关系。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("bb_start")
api.wait(60)
api.burst("bb_idle_f", 10, 8)
api.shot("bb_idle")

-- ① 面向树果搅拌机按 A → 是/否询问（默认「是」）
api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.wait(45)
api.burst("bb_talk_f", 12, 8)
api.shot("bb_talk")

-- ② 依次确认：是→引导说明/教学询问→逐条提示直到「选择要做树果搅拌机的树果」
for i = 1, 6 do
    api.tap("A", 5, 70)
    api.wait(30)
    api.shot(string.format("bb_step%d", i))
end

-- ③ A 打开树果选择背包（树果口袋）
api.tap("A", 5, 90)
api.wait(60)
api.burst("bb_bag_f", 12, 8)
api.shot("bb_bag")

-- ④ 背包内 A 打开操作菜单（决定 / 查看标签 / 取消）
api.tap("A", 5, 60)
api.wait(45)
api.burst("bb_menu_f", 8, 8)
api.shot("bb_menu")
api.tap("RIGHT", 4, 35)
api.wait(20)
api.shot("bb_menu_tag")
api.tap("A", 5, 90)
api.wait(60)
api.burst("bb_tag_open_f", 10, 8)
api.shot("bb_tag_01")

-- ⑤ No02..No43：标签页内 DOWN 逐只切换（每只 1 张 shot）
for i = 2, 43 do
    api.tap("DOWN", 4, 45)
    api.wait(25)
    api.shot(string.format("bb_tag_%02d", i))
end

-- ⑥ 底部边界：No43 再 DOWN 应停在 No43；UP 回 No42；B 返回树果背包
api.tap("DOWN", 4, 45)
api.wait(25)
api.shot("bb_tag_bottom")
api.tap("UP", 4, 45)
api.wait(25)
api.shot("bb_tag_up42")
api.tap("B", 5, 80)
api.wait(40)
api.shot("bb_tag_exit")
-- 特殊选果态再按 B 无响应（画面保持背包；bb_bag_exit 与 bb_tag_exit 相同）
api.tap("B", 5, 80)
api.wait(40)
api.shot("bb_bag_exit")

return api.S
