-- ============================================================================
-- _probe_contest_play.lua — 华丽大赛正式比赛过程/出招专项
--
-- 目的：按状态推进，逐轮覆盖 5 次「要使用哪个招式?」选择菜单与比赛过程：
--   - 停在每个出招菜单，拍初始项、上下移动光标/招式说明；
--   - 第 1 轮遍历 4 个招式并确认第 4 招，后续轮换选其余招式；
--   - 拍出招前后的表演/评分画面，最后停在结果页与后续页面。
--
-- 状态同步：用 press_until 按 A 直到 sContest 主任务 task3 的 func 低 16 位
-- 到达目标（出招菜单 = 0x78F9，结果页 = 0xE171）。两侧译文/动画速度不同，
-- 盲按固定次数会错位；press_until 停在菜单不再多按。
--
-- 存档：pc_warp.sav（mon=1 有传送术；Contest Pass 由场景写入）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

local TASK3_FUNC16 = 0x03004AA0   -- gTasks[3].func 低 16 位（实测任务表基址 0x03004A28）
local T_MENU       = 0x78F9       -- Task_HandleMoveSelectInput
local T_RESULT     = 0xE171       -- 结果页主任务（Normal 组实测）

local function await16(addr, value, timeout)
    api.S[#api.S + 1] = {
        act = "await", n = timeout or 3000, addr = addr, value = value,
        tag = string.format("await_%04x", value),
    }
end

local function press_until(key, addr, value, timeout, gap)
    api.S[#api.S + 1] = {
        act = "press_until", key = key or "A", addr = addr, value = value,
        n = timeout or 9000, gap = gap or 30, hold = 4,
    }
end

local function shot_move_menu(round, tag, down_moves)
    api.shot(string.format("play_r%d_%s", round, tag))
    for i = 1, down_moves do
        api.tap("DOWN", 5, 25)
        api.shot(string.format("play_r%d_%s_m%d", round, tag, i))
    end
end

L.preamble(api)
api.shot("play_start")

-- ① 报名（与 _probe_contest_full 相同）
api.warp{ map = "6:0", x = 5, y = 4, mon = 1 }
api.wait(150)
api.shot("play_lobby")

api.poke{
    { sb1 = 0x5D8, width = 2, value = 266, note = "keyItems[10]=ContestPass" },
    { sb1 = 0x5DA, width = 2, value = 1, note = "qty=1" },
}

api.tap("UP", 4, 12)
api.tap("A", 6, 60)
api.tap("A", 5, 45)
api.tap("A", 5, 45)
api.tap("A", 5, 55)   -- 参赛
api.tap("A", 5, 60)   -- 类别 1 Cool
api.tap("A", 5, 60)   -- 队伍第 1 只
api.tap("A", 5, 60)   -- 确认
api.tap("A", 5, 90)   -- YES
api.wait(240)
api.shot("play_enter")

-- ② 推进到第 1 个出招菜单（之前开场/评委/第一次展示都按 A 跳过，停在菜单）
press_until("A", TASK3_FUNC16, T_MENU, 9000, 30)
await16(TASK3_FUNC16, T_MENU, 900)
api.shot("play_menu_r1_c0")
api.burst("play_menu_r1_idle_f", 4, 8)

-- 光标向下遍历 4 项（第 4 次一圈回到 0），每项拍招式说明
api.tap("DOWN", 5, 25); api.shot("play_menu_r1_c1")
api.tap("DOWN", 5, 25); api.shot("play_menu_r1_c2")
api.tap("DOWN", 5, 25); api.shot("play_menu_r1_c3")
api.tap("DOWN", 5, 25); api.shot("play_menu_r1_c0wrap")

-- B 返回「要使用哪个招式?」提示，再 A 重新打开菜单
api.tap("B", 5, 40)
api.shot("play_menu_r1_back")
api.tap("A", 5, 40)
await16(TASK3_FUNC16, T_MENU, 600)
api.shot("play_menu_r1_reopen")

-- 选第 2 招（c1: 起风）：从 c0 往下 1 格
api.tap("DOWN", 5, 25)
api.shot("play_menu_r1_pick2")
api.tap("A", 5, 30)
api.shot("play_r1_appeal1")
api.burst("play_r1_appeal_f", 10, 6)

-- ③ 第 2 个出招菜单：光标应保留 c1，选第 3 招（c1→c2）
press_until("A", TASK3_FUNC16, T_MENU, 9000, 30)
await16(TASK3_FUNC16, T_MENU, 900)
api.shot("play_menu_r2_c1")
api.tap("DOWN", 5, 25)
api.shot("play_menu_r2_c2")
api.tap("A", 5, 30)
api.shot("play_r2_appeal1")
api.burst("play_r2_appeal_f", 10, 6)

-- ④ 第 3 个出招菜单：c2→c3 选第 4 招，随后 c3→c0 选第 1 招
press_until("A", TASK3_FUNC16, T_MENU, 9000, 30)
await16(TASK3_FUNC16, T_MENU, 900)
api.shot("play_menu_r3_c2")
api.tap("DOWN", 5, 25)
api.shot("play_menu_r3_c3")
api.tap("A", 5, 30)
api.shot("play_r3_appeal1")
api.burst("play_r3_appeal_f", 10, 6)

-- ⑤ 第 4 个出招菜单：c3→UP→c2 选第 3 招（继续换招）
press_until("A", TASK3_FUNC16, T_MENU, 9000, 30)
await16(TASK3_FUNC16, T_MENU, 900)
api.shot("play_menu_r4_c3")
api.tap("UP", 5, 25)
api.shot("play_menu_r4_c2")
api.tap("A", 5, 30)
api.shot("play_r4_appeal1")
api.burst("play_r4_appeal_f", 10, 6)

-- ⑥ 第 5 个出招菜单：c2→UP→c1? 直接选当前 c2（聚宝功）或下移看重复文本
press_until("A", TASK3_FUNC16, T_MENU, 9000, 30)
await16(TASK3_FUNC16, T_MENU, 900)
api.shot("play_menu_r5_c2")
api.tap("UP", 5, 25)
api.shot("play_menu_r5_c1")
api.tap("A", 5, 30)
api.shot("play_r5_appeal1")
api.burst("play_r5_appeal_f", 10, 6)

-- ⑦ 最终结果页（2次审查结果）
press_until("A", TASK3_FUNC16, T_RESULT, 12000, 30)
await16(TASK3_FUNC16, T_RESULT, 900)
api.shot("play_result")
api.burst("play_result_f", 6, 8)

-- 结果后续页面/返回路径
for i = 1, 5 do
    api.tap("A", 5, 70)
    api.shot(string.format("play_after_result_%d", i))
end

api.shot("play_end")
return api.S
