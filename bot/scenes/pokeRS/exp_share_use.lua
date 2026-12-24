-- ============================================================================
-- exp_share_use.lua — 红宝石道具口袋「学习装置 → 使用」说明文本场景
--
-- 覆盖：
--   1. 背包道具口袋第 1 格学习装置（×2）与相邻列表项、底部说明框
--   2. 学习装置子菜单 2×2（使用/携带、丢弃/取消）逐项浏览光标后回到「使用」
--   3. 点击「使用」第 1 页「爸爸的话……/祐树!这种东西该用的时候就要」的
--      逐字打印过程与句末下箭头 ▼ 定型帧（句末半字 BUG 回归核心帧）
--   4. 第 2 页「用!」、关闭说明框回列表（数量仍 ×2，无残留）
--   5. 二次进入「使用」复验打印与箭头位置，再 B 退出子菜单、B 退出背包回野外
--
-- 默认存档：exp_share_use.sav（室内紫堇商店 10:7 (3,3)，道具口袋第 1 格学习装置
-- ×2，列表与用户报 BUG 截图一致；室内按键无野外遇敌分岔）。
-- 全程只按 START / 方向键 / A / B，不修改内存、不触发「携带/丢弃」确认。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")

local function body(api)
    -- 背包刚打开时光标已在第 1 格，UP×20 兜底回顶
    for _ = 1, 20 do api.tap("UP", 4, 8) end
    api.burst("es_bag_open_f", 6, 4)
    api.shot("es_bag_open")

    -- 子菜单 2×2：从「使用」出发 DOWN→丢弃 → RIGHT→取消 → UP→携带 → LEFT→使用
    api.tap("A", 4, 45)
    api.shot("es_submenu_use")
    api.tap("DOWN", 4, 25)
    api.shot("es_submenu_toss")
    api.tap("RIGHT", 4, 25)
    api.shot("es_submenu_cancel")
    api.tap("UP", 4, 25)
    api.shot("es_submenu_hold")
    api.tap("LEFT", 4, 25)
    api.shot("es_submenu_back_use")

    -- 点击「使用」：第 1 页逐字打印 + 定型帧（关键：句末「要」完整、箭头在右侧）
    api.tap("A", 4, 40)
    api.burst("es_p1_type_f", 20, 4)
    api.shot("es_use_p1")

    -- 第 2 页「用!」
    api.tap("A", 4, 40)
    api.burst("es_p2_type_f", 12, 4)
    api.shot("es_use_p2")

    -- 关闭说明框回列表：数量仍 ×2、底部恢复道具说明
    api.tap("A", 4, 45)
    api.shot("es_closed_back_list")

    -- 二次打开「使用」验证重进无残字、箭头位置一致
    api.tap("A", 4, 45)
    api.shot("es_reopen_submenu")
    api.tap("A", 4, 40)
    api.burst("es_reopen_p1_f", 16, 4)
    api.shot("es_reopen_p1")

    -- 只按 B 退出：关说明 → 关子菜单 → 关背包回野外
    api.tap("B", 4, 45)
    api.shot("es_exit_b1")
    api.tap("B", 4, 45)
    api.shot("es_exit_b2")
    api.tap("B", 4, 45)
    api.shot("es_exit_b3")
end

return L.make_scene(L.MENU.BAG, "es", body, { presses = 3 })
