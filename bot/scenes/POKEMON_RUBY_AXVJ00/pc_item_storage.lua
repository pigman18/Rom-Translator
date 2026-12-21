-- [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
-- 文档116: 默认存档自家 2F `map=1:1` 落点 `(4,2)`；流程覆盖开机文本/主菜单/取走存储丢弃/装饰；127 帧关键 001/008/009/013/023/032/041/067/094/103/115/127。
-- ============================================================================
-- pc_item_storage.lua — 家中电脑「道具寄存」全流程
--
-- 【目标】核对电脑相关各屏的译文与占位符（道具名 / 数量）位置：
--   ① 开机文本 → 电脑主菜单（四项 + 底部提示）
--   ② 道具寄存子菜单（四项 + 各自底部说明）
--   ③ 寄存 / 取出 / 丢弃的数量询问与结果（结果打在左下约 96px 宽的说明窗）
--   ④ 丢弃确认（日版三行 + 是/否小窗）
--   ⑤ 装饰子菜单（四项 + 各自底部说明）→ 关机
--
-- 【到达】默认存档读档后直接落在自家 2F（map=1:1）的 (4,2)；
--         电脑 bg 事件在 (0,1)，走到 (0,2) 面朝 UP 按 A。
--
-- 【同场景采美版汉化参考文案】同一场景、同一份存档，只换 translated：
--   python bot/run.py POKEMON_RUBY_AXVJ00 pc_item_storage ^
--       --translated "roms/translated/宝可梦红宝石美版汉化.gba"
--   2026-12-20 实测：美版汉化 ROM 能读这份存档（prove OK、pos=(4,2) loc=1:1，
--   walk 到位）。该次 origin 侧同时给出日版原版同屏，一帧三版对照。
--
-- ⚠ 本场景不用 talk：talk 的窗口判据按日版 TextPrinter 结构扫 EWRAM/IWRAM
--   （bot.lua scan_wins），美版 ROM 上扫不到窗口，等满超时才放行。
--   闸门改用 DISPCNT：野外 / 开机文本 / 主菜单 / 子菜单都是 0x7F60，BGxCNT
--   也相同（2026-12-20 实测），区分不了；选「存储道具」进背包列表才变 0x1740。
--   闸门放在那里：前面任何一步没打到，整场报错，不产出对照。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)
api.shot("pc_start")                              -- 2F (4,2)
api.walk("LEFT", 0, 2, 600, false, 20)            -- 站到电脑下沿 (0,2)
api.tap("UP", 4, 30)                              -- 面向电脑

-- ① 开机文本
api.tap("A", 4, 110)
api.burst("pc_boot_f", 6, 6)
api.shot("pc_boot")

-- 电脑主菜单：四项各截一帧（底部提示）
api.tap("A", 4, 90)
api.shot("pc_menu_item")                          -- ▶ 道具存储
api.tap("DOWN", 4, 20)
api.shot("pc_menu_mail")                          -- 邮箱
api.tap("DOWN", 4, 20)
api.shot("pc_menu_decor")                         -- 装饰物品
api.tap("DOWN", 4, 20)
api.shot("pc_menu_off")                           -- 关闭
for _ = 1, 3 do api.tap("UP", 4, 15) end          -- 回到第 1 项

-- ② 道具寄存子菜单：四项各截一帧（底部说明）
api.tap("A", 4, 90)
api.shot("pcs_withdraw")                          -- ▶ 取走道具（+ 底部说明）
api.tap("DOWN", 4, 20)
api.shot("pcs_deposit")                           -- 存储道具
api.tap("DOWN", 4, 20)
api.shot("pcs_toss")                              -- 丢弃道具
api.tap("DOWN", 4, 20)
api.shot("pcs_back")                              -- 返回
for _ = 1, 2 do api.tap("UP", 4, 15) end          -- 光标回到「存储道具」

-- ③ 寄存 21 个：选第 6 项 PP多项全补剂（道具口袋里像素宽度最大的名字，76px）
--    进入背包列表 = 本场第一个 DISPCNT 变化点（0x1740），作硬闸门：
--    前面任何一步没打到（没开成电脑/没进子菜单），这里整场报错。
api.tap("A", 4, 90)
api.await{ dispcnt = 0x1740, timeout = 600, tag = "deposit_list" }
api.burst("pc_deplist_f", 6, 6)
api.shot("pc_deposit_list")                       -- 背包列表，光标在第 1 项
for _ = 1, 5 do api.tap("DOWN", 4, 20) end
api.shot("pc_deposit_cursor6")
api.tap("A", 4, 90)
api.burst("pc_dep_howmany_f", 6, 6)
api.shot("pc_dep_howmany")                        -- 数量询问 ×01
api.tap("RIGHT", 4, 30)
api.tap("RIGHT", 4, 30)
api.shot("pc_dep_howmany_21")                     -- ×21
api.tap("A", 4, 90)
api.burst("pc_deposit_done_f", 8, 6)
api.shot("pc_deposit_done")                       -- 寄存结果（左下说明窗）
api.tap("A", 4, 90)
api.shot("pc_deposit_list_after")
api.tap("B", 4, 60)
api.shot("pcs_after_deposit")                     -- 子菜单，光标停在「存储道具」

-- ③ 取出 10 个：列表第 1 项 = 刚寄存的 PP多项全补剂
api.tap("UP", 4, 30)
api.tap("A", 4, 90)
api.burst("pc_wdlist_f", 6, 6)
api.shot("pc_withdraw_list")
api.tap("A", 4, 90)
api.burst("pc_wd_howmany_f", 6, 6)
api.shot("pc_wd_howmany")                         -- 数量询问 ×001
for _ = 1, 9 do api.tap("UP", 4, 12) end
api.shot("pc_wd_howmany_10")                      -- ×010
api.tap("A", 4, 90)
api.burst("pc_withdraw_done_f", 8, 6)
api.shot("pc_withdraw_done")                      -- 取出结果
api.tap("A", 4, 90)
api.shot("pc_withdraw_list_after")
api.tap("B", 4, 60)
api.shot("pcs_after_withdraw")                    -- 子菜单，光标在「取走道具」

-- ③ 丢弃 11 个
api.tap("DOWN", 4, 20)
api.tap("DOWN", 4, 20)
api.shot("pcs_on_toss")
api.tap("A", 4, 90)
api.burst("pc_tosslist_f", 6, 6)
api.shot("pc_toss_list")
api.tap("A", 4, 90)
api.burst("pc_toss_howmany_f", 6, 6)
api.shot("pc_toss_howmany")                       -- 数量询问 ×001
api.tap("RIGHT", 4, 30)
api.shot("pc_toss_howmany_11")                    -- ×011
api.tap("A", 4, 90)
api.burst("pc_toss_confirm_f", 8, 6)
api.shot("pc_toss_confirm")                       -- 丢弃确认（左下说明窗 + 是/否）
api.tap("A", 4, 90)
api.burst("pc_toss_done_f", 8, 6)
api.shot("pc_toss_done")                          -- 丢弃结果
api.tap("A", 4, 90)
api.shot("pc_toss_list_after")
api.tap("B", 4, 60)
api.shot("pcs_after_toss")

-- 返回主菜单
api.tap("DOWN", 4, 20)
api.shot("pcs_on_back")
api.tap("A", 4, 90)
api.shot("pc_menu_again")

-- ⑤ 装饰子菜单：四项各截一帧（底部说明）
api.tap("DOWN", 4, 20)
api.tap("DOWN", 4, 20)
api.shot("pc_menu_on_decor")
api.tap("A", 4, 90)
api.burst("pc_decor_f", 6, 6)
api.shot("pcd_decorate")
api.tap("DOWN", 4, 20)
api.shot("pcd_putaway")
api.tap("DOWN", 4, 20)
api.shot("pcd_toss")
api.tap("DOWN", 4, 20)
api.shot("pcd_back")
api.tap("B", 4, 60)
api.shot("pc_menu_after_decor")                  -- 回主菜单，光标在第 1 项

-- 关机：选「关闭」后没有提示文本，直接回到房间（2026-12-20 实测，日版/美版汉化同）。
-- 面向电脑再按 A 会重新开机，场景到此为止。
for _ = 1, 3 do api.tap("DOWN", 4, 15) end      -- 第 1 项 → 第 4 项
api.shot("pc_menu_on_off")
api.tap("A", 4, 90)
api.burst("pc_off_f", 6, 6)
api.shot("pc_room_after")

return api.S
