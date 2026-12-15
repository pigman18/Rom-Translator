-- ============================================================================
-- _probe_contest_5char.lua — 五字宝可梦名（多刺菊石兽）结果页排版验收
-- 脚本同 _probe_contest_full，默认存档改 contest_5char.sav。
--
-- 【为什么新建】contest_run.lua 只跑 30 轮 A，实测停在第一轮表演，
--   没有到评分/名次/结果页。本探针加大 A 次数、缩短 wait，专门覆盖：
--   全部选手表演 → 评分 → 一次审查 → 二次审查 → 名次/结果。
--   只用于「未汉化固定日文」盘点，不作为验收。
--
-- 【存档】pc_warp.sav（mon=1 带传送术）；Contest Pass 与硬币由场景写入。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("cf_start")

-- ① 跳到 Verdanturf 大赛大厅报名台
api.warp{ map = "6:0", x = 5, y = 4, mon = 1 }
api.wait(150)
api.shot("cf_lobby")

-- ② Contest Pass 塞进重要物品口袋
api.poke{
    { sb1 = 0x5D8, width = 2, value = 266, note = "keyItems[10]=ContestPass" },
    { sb1 = 0x5DA, width = 2, value = 1, note = "qty=1" },
}

-- ③ 报名：柜台 → 两页招呼 → 菜单 → 类别 → 选怪 → 确认
api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.tap("A", 5, 45)
api.tap("A", 5, 45)
api.tap("A", 5, 55)   -- 参赛
api.tap("A", 5, 60)   -- 类别 1
api.tap("A", 5, 60)   -- 队伍第 1 只
api.tap("A", 5, 60)   -- 确认
api.tap("A", 5, 90)   -- YES
api.wait(240)
api.shot("cf_enter")

-- ④ 主循环：持续推进，覆盖全部表演与评分/名次页
for i = 1, 300 do
    api.tap("A", 5, 60)
    api.shot(string.format("cf_%03d", i))
    if i % 5 == 0 then
        api.burst(string.format("cf_b%03d_f", i), 4, 6)
    end
end
api.shot("cf_end")

return api.S
