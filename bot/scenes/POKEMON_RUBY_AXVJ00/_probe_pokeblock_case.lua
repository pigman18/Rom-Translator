-- ============================================================================
-- _probe_pokeblock_case.lua — 宝可方块盒（Pokéblock Case）
--
-- 存档 bag.sav 没有盒子，所以运行时把 keyItems[10]=273（ITEM_POKEBLOCK_CASE）
-- 写进去；再从 START → 背包 → 重要物品 → 第 11 项使用。
-- 用于盘点盒子界面的固定标签（FEEL/Lv 等）与 CN 参考。
-- 只读采集，不改存档。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("pbc_start")

api.poke{
    { sb1 = 0x5D8, width = 2, value = 273, note = "keyItems[10]=PokeblockCase" },
    { sb1 = 0x5DA, width = 2, value = 1, note = "qty=1" },
}

L.open_menu_at(api, L.MENU.BAG)
api.shot("pbc_menu")
api.tap("A", 4, 60)
api.shot("pbc_bag")

-- 背包口袋：道具 → 精灵球 → 招式学习器 → 树果 → 重要物品
for i = 1, 4 do
    api.tap("RIGHT", 4, 40)
    api.shot(string.format("pbc_pocket%d", i))
end

-- 重要物品列表：已有 10 个 + 第 11 个是盒子
for _ = 1, 12 do api.tap("UP", 4, 8) end
for i = 1, 10 do
    api.tap("DOWN", 4, 18)
    if i % 3 == 0 then api.shot(string.format("pbc_item%d", i)) end
end
api.shot("pbc_item_case")

api.tap("A", 4, 45)
api.shot("pbc_item_menu")
api.tap("A", 4, 60)
api.burst("pbc_case_f", 24, 6)
api.shot("pbc_case1")
api.wait(60)
api.shot("pbc_case2")
api.burst("pbc_case_end_f", 10, 6)
api.shot("pbc_case_end")

return api.S
