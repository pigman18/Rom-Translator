-- ============================================================================
-- safari_zone.lua — 狩猎地带（沙湖乐园）完整流程验收场景
--
-- 覆盖：
--   1) 入口付款进入（Route121_SafariZoneEntrance 23:0）
--   2) Safari Zone Southeast（26:3）草丛遇敌
--   3) 战斗四格选项逐格光标（精灵球/树果块/靠近/逃跑，四格内容与光标）
--   4) 投狩猎球捕获走路草（+ 拒绝起昵称返回野外）
--
-- 存档：复用 story_sync_pc_warp.sav（复制自 Ruby pc_warp.sav，Route118 68:7，
--       队伍 #1 带传送术），运行期写入 keyItems[10]=ITEM_POKEBLOCK_CASE(273)、
--       金钱已有 151533；用 api.warp 跳到入口 (10,4)，踩 (8,4) 触发付款脚本。
--
-- 确定性设计：
--   · 用 api.pokecart 把 Sapphire 26:3 land 遇敌表（0x083791F4）12 槽全改为
--     species=43(走路草) lv25（由 scripts/encounter/fix_encounter.py --emit-lua
--     生成），两侧必遇同一只怪，不依赖 RNG 追格。
--   · 投球前把 JP gRngValue(0x03004748) 钉为 0x000001C9：该种子连续 35 个
--     Random() 高 16 位均 < 捕获取整阈值(55187)，首次投球两侧都形成 4 次
--     摇晃并捕获，帧序对齐。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

local ADDR_RNG = 0x03004748
local CATCH_SEED = 0x000001C9

L.preamble(api)
api.shot("sv_start")

-- 补上 Pokéblock Case（检查口袋首空位 keyItems[10]）
api.poke{
    { sb1 = 0x5D8, width = 2, value = 273, note = "keyItems[10]=PokeblockCase" },
    { sb1 = 0x5DA, width = 2, value = 1, note = "qty=1" },
}

-- 从室外地图传送到入口室内（WarpIntoMap 走完整地图加载，重置对象/临时变量）
api.warp{ map = "23:0", x = 10, y = 4, mon = 1 }
api.wait(240)

-- 左走踩 (8,4) 付款触发点（传送落地后前两下方向键会被吃掉）
for i = 1, 3 do api.tap("LEFT", 8, 80) end
api.shot("sv_entrance")
api.burst("sv_counter_b", 6, 8)

-- 推进入口全部对话框（两侧译文分页数不同，统一按 10 次 A 跑完）
for i = 1, 10 do api.tap("A", 4, 120) end
api.wait(360)
api.shot("sv_safari_in")

-- 进入东南区入口 (32,35)，向左走到草丛边 (22,35)
api.walk("LEFT", 22, 35, 600, true, 10)
api.shot("sv_grass_pos")

-- 固定 26:3 land 遇敌表 12 槽：species=43(走路草) lv25
local WILD = 0x083791F4  -- Sapphire JP 26:3 land 表（比 Ruby 少 8 字节）
api.pokecart{
    { addr = WILD + 0x00, width = 4, value = 0x002B1919, note = "slot0 sp=43 lv25" },
    { addr = WILD + 0x04, width = 4, value = 0x002B1919, note = "slot1 sp=43 lv25" },
    { addr = WILD + 0x08, width = 4, value = 0x002B1919, note = "slot2 sp=43 lv25" },
    { addr = WILD + 0x0C, width = 4, value = 0x002B1919, note = "slot3 sp=43 lv25" },
    { addr = WILD + 0x10, width = 4, value = 0x002B1919, note = "slot4 sp=43 lv25" },
    { addr = WILD + 0x14, width = 4, value = 0x002B1919, note = "slot5 sp=43 lv25" },
    { addr = WILD + 0x18, width = 4, value = 0x002B1919, note = "slot6 sp=43 lv25" },
    { addr = WILD + 0x1C, width = 4, value = 0x002B1919, note = "slot7 sp=43 lv25" },
    { addr = WILD + 0x20, width = 4, value = 0x002B1919, note = "slot8 sp=43 lv25" },
    { addr = WILD + 0x24, width = 4, value = 0x002B1919, note = "slot9 sp=43 lv25" },
    { addr = WILD + 0x28, width = 4, value = 0x002B1919, note = "slot10 sp=43 lv25" },
    { addr = WILD + 0x2C, width = 4, value = 0x002B1919, note = "slot11 sp=43 lv25" },
}

-- 草丛内上下往返直到遇敌
api.hunt{ dir = "UP", x = 22, y = 35, steps = 120, timeout = 120 }
api.await{ any_of = { 0x0000, 0xBF40 }, timeout = 1200, tag = "battle" }
api.burst("sv_battle_trans", 16, 8)
api.wait(60)
api.shot("sv_battle_in")

-- 战斗开场台词 → 四格选项菜单
api.tap("A", 4, 80)
api.burst("sv_menu_in", 8, 8)
api.shot("sv_menu_ball")
api.tap("RIGHT", 4, 30)
api.shot("sv_menu_pokeblock")
api.tap("DOWN", 4, 30)
api.shot("sv_menu_run")
api.tap("LEFT", 4, 30)
api.shot("sv_menu_go_near")
api.tap("UP", 4, 30)
api.shot("sv_menu_ball_back")

-- 投球前钉 JP gRngValue，保证两侧首次投球即捕获（4 次摇晃）
api.poke{ { addr = ADDR_RNG, width = 4, value = CATCH_SEED,
            note = "JP gRngValue: 保证首次投球捕获" } }
api.tap("A", 4, 80)
api.burst("sv_throw", 40, 6)
api.shot("sv_throw_end")
api.tap("A", 4, 100)
api.shot("sv_after_throw")
api.tap("A", 4, 100)
api.shot("sv_caught")
api.tap("A", 4, 100)
api.shot("sv_caught2")
api.tap("A", 4, 100)
api.shot("sv_nick_prompt")
-- 选择「否」（默认光标在「是」，向下移动）
api.tap("DOWN", 4, 30)
api.shot("sv_nick_no")
api.tap("A", 4, 100)
api.burst("sv_after_no", 16, 8)
api.shot("sv_after_no_end")
api.wait(240)
api.shot("sv_end")

return api.S
