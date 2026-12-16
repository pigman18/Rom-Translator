-- ============================================================================
-- _probe_hall_of_fame_main.lua — 主存档（translated.sav）版：室外传送术瞬移殿堂
--       → 殿堂大合照（主存档默认日文昵称/物种名接入中文 + 自定义中文名）
-- 存档：main_save_hof.sav（由用户主存档
--       roms/outputs/POKEMON_RUBY_AXVJ00_translated.sav 原样复制后，用
--       scripts/warp/warp_tool.py --apply --mon 1 给 2 号位植入传送术派生；
--       主存档位于 MauvilleCity 0:2 (22,6)，队伍 Lv4..20、含一枚蛋）。
-- 路线：室外直接 api.warp 写 lastHealLocation -> 殿堂房间 16:11 (7,16)
--       → 读档地图 OnFrame 自动触发 EnterHallOfFame（大吾带路对白→记录机器）
--       → GameClear → 逐个展示主存档 6 只（大合照）→ 玩家信息页稳定停留。
-- 说明：主存档队伍低等级且默认战斗风格为 Shift；实测瞬移冠军房间 16:4 可
--       命中并触发大吾战前对白，但击败冠军会触发换人提示与升级学招分支，
--       无法用固定按键稳定跑完；故主存档整轮直达殿堂 16:11，保留原队伍数据。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("hm_start")

-- 主存档在 MauvilleCity 室外 → 传送术瞬移殿堂房间 16:11 入口 (7,16)
api.warp{ map = "16:11", x = 7, y = 16, mon = 1, timeout = 1500 }
api.shot("hm_warp_enter")
api.wait(180)
api.shot("hm_dlg1")

-- 大吾带路对白 → 记录机器动画（12 次 A）
for i = 1, 12 do
    api.tap("A", 4, 60)
    api.shot(string.format("hm_talk%02d", i))
end

-- 殿堂自动逐只展示 6 只 + 登入名人堂恭喜大合照 + 训练家 + 玩家信息页
for i = 1, 22 do
    api.wait(60)
    api.shot(string.format("hm_hof%02d", i))
end
api.wait(60)
api.shot("hm_end_hold")
return api.S
