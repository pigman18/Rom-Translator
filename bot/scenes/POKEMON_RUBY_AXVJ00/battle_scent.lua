-- ============================================================================
-- battle_scent.lua — 香甜气息强制遇敌（**不写死 species**）
--
-- 【固定遇敌原理（本场景的核心）】
--   不靠钉 RNG、不靠写 gBattleMons species，而是**改遇敌表**：
--   scripts/battle/fix_encounter.py 把目标地图 land 表的 12 个槽全部
--   改成同一 species（Route110 → 354 负电拍拍）。
--
--   源码依据（pokeruby src/wild_encounter.c）：
--     landMonsInfo->wildPokemon[ChooseWildMonIndex_Land()].species
--   ChooseWildMonIndex_Land() = Random()%100 分 12 档 → 返回 0..11
--   ⇒ 12 槽同物种时，**无论 RNG 落哪档结果都一样**，随机性被消灭而非追逐。
--
--   ⚠ 旧前提：origin 与 translated 两侧 ROM 都要打同一份补丁，
--     否则一侧仍是混合表、另一侧固定，对照不成立。
--   ★ 2026-12-25 起：标准流水线不改 ROM，改用场景内 api.pokecart 运行时把
--     Route110 12 槽统一写成 354 Lv13（原表 354 槽等级）；不再需要
--     work/_fixtest/*_n354.gba。下方旧用法仅保留作历史参考。
--
-- 【操作路线】（_probe_scent 实测确认）
--   野外 → START → 第2项「ポケモン」→ A → 队伍列表
--   → DOWN×5 选第6只（带香甜气息）→ A → 动作菜单第1项 → A
--
-- 用法：
--   python bot/run.py POKEMON_RUBY_AXVJ00 battle_scent \
--     --save roms/outputs/POKEMON_RUBY_AXVJ00_translated.sav \
--     --origin work/_fixtest/origin_n354.gba \
--     --translated work/_fixtest/trans_n354.gba
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

-- 2026-12-25：标准流水线用未改动的 origin/translated ROM，旧做法依赖预先
-- 打好 species=354 补丁的 ROM 副本（work/_fixtest/*_n354.gba），否则两侧随机
-- 遇到不同野生（实测 origin ゴクリン Lv12 / translated 负电拍拍 Lv13）。
-- 改为运行时 pokecart 把 Route110 land 12 槽统一为 354、Lv13（原表 354 槽等级）。
local WILD = 0x083786D0
local SPECIES = tonumber(os.getenv("BOT_SPECIES") or "") or 354
local LEVEL   = tonumber(os.getenv("BOT_LEVEL") or "") or 13
local word = (SPECIES << 16) | ((LEVEL & 0xFF) << 8) | (LEVEL & 0xFF)
local cells = {}
for i = 0, 11 do
    cells[#cells + 1] = { addr = WILD + i * 4, width = 4, value = word, note = "s" .. i }
end

L.preamble(api)
api.shot("sc_ov")
api.pokecart(cells)

-- ① 进宝可梦菜单
L.open_menu_at(api, L.MENU.POKEMON)
api.tap("A", 4, 90)
api.burst("sc_party_enter", 8, 6)

-- ② 选第 6 只（带香甜气息）
for i = 1, 5 do api.tap("DOWN", 4, 26) end
api.shot("sc_party_last")

-- ③ 动作菜单 → 第 1 项（野外招式）
api.tap("A", 4, 70)
api.shot("sc_action_menu")
api.tap("A", 4, 70)
api.burst("sc_cast", 10, 6)
api.shot("sc_after_cast")

-- ④ 等进战斗
api.await{ any_of = { 0x0000, 0xBF40 }, timeout = 1500, tag = "battle" }
api.burst("sc_battle_in", 8, 6)
api.shot("sc_in_battle")

-- ⑤ 推台词到主菜单，拍血条定态
for i = 1, 3 do api.tap("A", 4, 40) end
api.burst("sc_menu", 12, 4)
api.shot("sc_menu_settled")

return api.S
