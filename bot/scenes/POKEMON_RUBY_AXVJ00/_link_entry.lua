-- ============================================================================
-- _link_entry.lua — 双实例 link 的 --script 入口
--
-- mGBA 0.11 dev 一次加载两个游戏时，同一个 --script 会在**两个核上各跑一遍**。
-- 本入口按 ROM 头标题区分两侧（runner 把工作副本标题改成 LINKORIG/LINKTRANS），
-- 设置 _G.BOT_LINK_SIDE / OUTPUT / SAV_PROOF / SAV_POS，再走正常 main.lua。
-- 配置由 scripts/link/run_link.py 生成 work/_link_trade/link_config.lua。
-- ============================================================================
local root = "C:/code/GBA-Rom-Translator"
local config_path = os.getenv("BOT_LINK_CONFIG")
    or (root .. "/work/_link_trade/link_config.lua")
local cfg = assert(loadfile(config_path))()
local title = emu:getGameTitle() or ""
local side
if title:find("LINKORIG", 1, true) then
    side = "origin"
elseif title:find("LINKTRANS", 1, true) then
    side = "translated"
else
    error("link_entry: unknown ROM title " .. tostring(title))
end

_G.BOT_LINK_SIDE     = side
_G.BOT_LINK_OUTPUT   = cfg[side].output
_G.BOT_LINK_SAV_PROOF = cfg[side].proof
_G.BOT_LINK_SAV_POS   = cfg[side].pos

dofile(root .. "/bot/scenes/POKEMON_RUBY_AXVJ00/main.lua")
