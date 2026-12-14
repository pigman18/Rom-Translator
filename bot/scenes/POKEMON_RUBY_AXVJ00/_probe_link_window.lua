-- ============================================================================
-- _probe_link_trade_home.lua — 双实例 Trade Center 首页专项验收
--
-- 只到“队伍总览/选宝可梦”首页，采集初始、方向键重绘、菜单关闭后的首页。
-- 不进入交换确认，不推进交换流程。每侧仅保留 6 张必要单帧及 dump。
-- 前置走位沿用已实测的 trade6 路径：2F (7,2) 柜台 → 25:25 双侧触发点。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/" .. os.getenv("BOT_GAME_ID") .. "/_lib.lua")
local api = L.new()

L.preamble(api)

api.warp{ map = "10:6", x = 8, y = 8, mon = 1 }
api.wait(180)
api.walk("RIGHT", 9, 8, 600, true)
api.walk("UP", 9, 5, 600, true)
api.walk("LEFT", 7, 5, 600, true)
api.walk("UP", 7, 4, 600, true)
api.tap("UP", 4, 12)
api.talk{ timeout = 240, soft = false }

-- 对话 → YES → 保存。这里不批量截图，只执行真实对话步骤。
for _ = 1, 16 do
    api.tap("A", 5, 55)
end
-- 房间地图已载入时，最后一个对话窗口仍可能短暂持有移动锁。
-- 明确等待解锁，避免把尚未可走的房间误判为座椅阻挡。
api.wait(120)

-- 进 25:25：先撞桌椅墙停 y=6，再按侧走到各自触发点。
api.roam{ seq = { "UP" }, steps = 3 }
if _G.BOT_SIDE_ACTIVE == "origin" then
    api.walk("LEFT", 4, 6, 600, true)
    api.walk("UP", 4, 5, 600, true)
else
    api.walk("RIGHT", 7, 6, 600, true)
    api.walk("UP", 7, 5, 600, true)
end
api.tap("A", 6, 40)

-- 等双方真实进入首页。只等待，不用连按 A 代替状态判定。
for _ = 1, 40 do
    api.wait(120)
end
api.shot("home_initial")
-- 读取 Trade Center 选宠页的 TextWindow 实例与模板指针（只读）。
api.probe{ addr = 0x03004754, len = 0x10, tag = "trade_globals" }
api.probe{ addr = 0x02017004, len = 0x40, tag = "trade_window" }
api.probe{ addr = 0x0201F004, len = 0x40, tag = "trade_link_window" }
api.probe{ addr = 0x03000328, len = 0x40, tag = "sTempWindow" }
-- 只读取证：13 个 256B 私有 OAM 文本缓冲 + OAM 表，用于核对替换索引。
-- bot 单次 probe 上限 1024B，按 0x400 分段覆盖 0x0201D000..0x0201DFFF。
for i = 0, 3 do
    api.probe{ addr = 0x0201D000 + i * 0x400, len = 0x400,
               tag = string.format("home_oam_bufs_%d", i) }
end
api.probe{ addr = 0x07000000, len = 0x400, tag = "home_oam" }
api.probe{ addr = 0x0201DF00, len = 0x20, tag = "trade_name_diag" }

-- 两侧执行相同局部输入，验证选择/切换后的首页重绘。
api.tap("DOWN", 5, 60)
api.shot("home_down")
api.tap("UP", 5, 60)
api.shot("home_up")
api.tap("RIGHT", 5, 60)
api.shot("home_right")
api.tap("LEFT", 5, 60)
api.shot("home_left")

-- 打开再关闭第一项菜单，强制返回首页；不采集菜单本身、不确认交换。
api.tap("A", 5, 60)
api.wait(30)
api.tap("B", 5, 60)
api.shot("home_menu_close")

return api.S
