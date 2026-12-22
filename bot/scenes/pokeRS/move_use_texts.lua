-- ============================================================================
-- move_use_texts.lua — 我方依次使出全部 354 个招式，采集「技能使出文本」
--
-- 基础：master_ball_catch_pc 场景（all 存档，Route121 草地，第 6 只甜甜香气遇敌）。
-- 固定条件（运行时金手指，不改磁盘 ROM）：
--   · 敌方：皮卡丘 Lv100，无招式（4 槽 moves=0、pp=0 → 只能挣扎）；
--     除自爆/大爆炸（120/153）用 DAMP、一击必杀（12/32/90/329）用 STURDY 外，
--     统一 BATTLE_ARMOR 防会心；HP 388、防御/特防 9999、速度 1。
--   · 我方：Swampert（Lv100，Metronome/OHKO 招式临时 Lv99 防被调用 OHKO），
--     每回合 4 槽只保留第 1 招 = 当前招式 id（金手指强行学会），pp0=63；
--     能力阶级每次复位（命中 ACC=+6、EVA=0，敌方 EVA=-6 → 我方招式必中，
--     敌方 EVA=0/我方 EVA=0 → 敌方挣扎 100% 命中）。
--   · 每次复位 volatile 状态（status1/2、gStatuses3、gDisableStructs、
--     gSideStatuses、gSideTimers、gWeather、gWishFutureKnock、gLast*、gLockedMoves）。
--   · 每帧钉 RNG（capture_until rng_addr/rng_value），减少两侧分叉。
--   · 接棒（226）与挥指（118）临时把队伍 2~6 号 HP 写 0，阻止换人/被挥指调用接棒。
--   · 吹飞(18)/吼叫(46)/瞬间移动(100) 会结束野生战斗：采集后重新用甜甜香气遇敌。
--
-- 采集帧数：默认每招只拍 1 帧（首条技能使出文本）；多段招式拍固定 N 帧，
-- 确保 origin / translated 两侧帧数一致（manifest pairs 对齐）：
--   两回合蓄力/飞行/挖洞/潜水/弹跳/日光束/旋风刀/神鸟猛击 = 4，火箭头锤 = 5；
--   破坏光线/爆炸烈焰/加农水炮/疯狂植物（蓄力一回合）= 4；
--   大闹一番/花瓣舞/逆鳞 = 7，吵闹 = 6，滚动/冰球 = 10，忍耐 = 9；
--   挥指/模仿/写生/梦话/鹦鹉学舌/借助/接棒/临别礼物 = 2；
--   变身 = 4，集中猛击 = 4，灭亡之歌 = 6；
--   吹飞/吼叫/瞬间移动 = 3；玉石俱碎(湿气阻止)/识破/气味侦测 = 4（含额外效果消息）。
--
-- 运行（默认 all 354 招）：
--   python bot/run.py POKEMON_RUBY_AXVJ00 move_use_texts --timeout 1800
--   python bot/run.py POKEMON_RUBY_AXVJ00 move_use_texts \
--     --translated "roms/translated/宝可梦红宝石美版汉化.gba" --variant us --timeout 1800
-- 调试可设 BOT_MOVES=19,37,63 只跑指定招式。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local P = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/profile.lua")

local GAMES = {}
for _, key in ipairs({ "ruby_jp", "ruby_us", "sapphire_jp", "sapphire_us" }) do
    local p = P[key]
    GAMES[key] = {
        wild = p.wild,
        battle_mons = p.battle_mons,
        battler_controller = p.battler_controller,
        menu_val = p.menu_val,
        move_menu_val = p.move_menu_val,
        battle_window = p.battle_window,
        state_off = p.battle_window_state_off,
        index_off = p.battle_window_index_off,
        battle_display_string = p.battle_display_string,
        player_party = p.player_party,
        rng = p.rng,
        rng_seed = p.rng_seed,
        statuses3 = p.statuses3,
        disable_structs = p.disable_structs,
        side_statuses = p.side_statuses,
        side_timers = p.side_timers,
        weather = p.weather,
        wish_future = p.wish_future,
        last_printed_moves = p.last_printed_moves,
        last_moves = p.last_moves,
        locked_moves = p.locked_moves,
    }
end

return L.define_scene({
    games = GAMES,
    build = function(api, cfg)
        local WILD = cfg.wild
        local BM = cfg.battle_mons
        local ENEMY = BM + 0x58
        local CTRL = cfg.battler_controller
        local MENU_VAL = cfg.menu_val
        local MOVE_MENU_VAL = cfg.move_menu_val
        local WIN = cfg.battle_window
        local SOFF = cfg.state_off
        local IOFF = cfg.index_off
        local GSTR = cfg.battle_display_string
        local PARTY = cfg.player_party
        local RNG = cfg.rng
        local RNG_SEED = cfg.rng_seed
        local ADDR = {
            statuses3 = cfg.statuses3,
            disable = cfg.disable_structs,
            sideStatuses = cfg.side_statuses,
            sideTimers = cfg.side_timers,
            weather = cfg.weather,
            wishFuture = cfg.wish_future,
            lastPrinted = cfg.last_printed_moves,
            lastMoves = cfg.last_moves,
            lockedMoves = cfg.locked_moves,
        }

        local SPECIES, LEVEL = 25, 100
        local PLAYER_SPECIES = 285       -- ラグラージ（all 存档首位）
        local ORIG_HP = { 388, 305, 346, 282, 268, 38 }  -- 存档队伍 6 只 curHP

        local O_KO = { [12]=true, [32]=true, [90]=true, [329]=true }   -- 一击必杀
        local O_DAMP = { [120]=true, [153]=true }                     -- 玉石俱碎 / 大爆炸
        local O_END = { [18]=true, [46]=true, [100]=true }            -- 吹飞/吼叫/瞬间移动
        local O_PARTY0 = { [118]=true, [226]=true }                   -- 挥指/接棒：临时队伍其余 HP=0
        local O_LV99 = { [118]=true, [12]=true, [32]=true, [90]=true, [329]=true }
        local O_STURDY = { [12]=true, [32]=true, [90]=true, [329]=true }
        local O_LOCK_ETC = {}

        local SHOTS = {
            [13]=4, [19]=4, [76]=4, [91]=4, [130]=5, [143]=4, [291]=4, [340]=4,
            [63]=4, [307]=4, [308]=4, [338]=4,
            [37]=7, [80]=7, [200]=7,
            [205]=10, [301]=10,
            [253]=6, [117]=9,
            [144]=4, [264]=4, [195]=6,
            [102]=2, [118]=2, [119]=2, [166]=2, [214]=2, [274]=2, [226]=2, [262]=2,
            [18]=3, [46]=3, [100]=3, [120]=4, [193]=4, [316]=4,
        }

        local function await16(addr, value, timeout, tag)
            api.S[#api.S + 1] = { act = "await", n = timeout or 3000,
                                  addr = addr, value = value, tag = tag or "await16" }
        end

        local function enemy_writes(tag)
            local w = {}
            local function add(addr, width, value, note)
                w[#w + 1] = { addr = addr, width = width, value = value,
                              note = tag .. " " .. note }
            end
            add(ENEMY + 0x00, 2, SPECIES, "sp")
            add(ENEMY + 0x02, 2, 1, "atk=1")
            add(ENEMY + 0x04, 2, 9999, "def=9999")
            add(ENEMY + 0x06, 2, 1, "spe=1")
            add(ENEMY + 0x08, 2, 1, "spa=1")
            add(ENEMY + 0x0A, 2, 9999, "spd=9999")
            add(ENEMY + 0x0C, 4, 0, "moves0/1=0")
            add(ENEMY + 0x10, 4, 0, "moves2/3=0")
            add(ENEMY + 0x18, 4, 0, "stages0-3=0")
            add(ENEMY + 0x1C, 4, 0, "stages4-7=0")
            add(ENEMY + 0x20, 1, 4, "ability=BATTLE_ARMOR")
            add(ENEMY + 0x21, 1, 0, "type1=normal")
            add(ENEMY + 0x22, 1, 0, "type2=normal")
            add(ENEMY + 0x24, 4, 0, "pp=0")
            add(ENEMY + 0x28, 2, 388, "hp=388")
            add(ENEMY + 0x2A, 1, LEVEL, "lv100")
            add(ENEMY + 0x2C, 2, 388, "maxhp=388")
            add(ENEMY + 0x2E, 2, 0, "item=0")
            add(ENEMY + 0x4C, 4, 0, "status1=0")
            add(ENEMY + 0x50, 4, 0, "status2=0")
            return w
        end

        local function move_writes(mid, tag)
            local w = {}
            local function add(addr, width, value, note)
                w[#w + 1] = { addr = addr, width = width, value = value,
                              note = tag .. " " .. note }
            end
            -- 我方 BattleMon
            add(BM + 0x00, 2, PLAYER_SPECIES, "sp=285")
            add(BM + 0x02, 2, 100, "atk=100")
            add(BM + 0x04, 2, 9999, "def=9999")
            add(BM + 0x06, 2, 9999, "spe=9999")
            add(BM + 0x08, 2, 100, "spa=100")
            add(BM + 0x0A, 2, 9999, "spd=9999")
            add(BM + 0x0C, 2, mid, "move0=" .. mid)
            add(BM + 0x0E, 2, 0, "move1=0")
            add(BM + 0x10, 2, 0, "move2=0")
            add(BM + 0x12, 2, 0, "move3=0")
            add(BM + 0x18, 4, 0x06060606, "stages0-3=6")
            add(BM + 0x1C, 4, 0x000C0606, "stages4-7=6,6,acc12,eva0")
            add(BM + 0x20, 1, 4, "ability=BATTLE_ARMOR")
            add(BM + 0x21, 1, 11, "type1=water")
            add(BM + 0x22, 1, 4, "type2=ground")
            add(BM + 0x24, 4, 0x3F, "pp0=63")
            add(BM + 0x28, 2, 388, "hp=388")
            local lvl = O_LV99[mid] and 99 or 100
            add(BM + 0x2A, 1, lvl, "lv=" .. lvl)
            add(BM + 0x2C, 2, 388, "maxhp=388")
            add(BM + 0x2E, 2, 0, "item=0")
            add(BM + 0x4C, 4, 0, "status1=0")
            add(BM + 0x50, 4, 0, "status2=0")

            -- 敌方（文字与状态复位）
            local ew = enemy_writes(tag)
            for _, x in ipairs(ew) do
                if x.addr ~= ENEMY + 0x0C and x.addr ~= ENEMY + 0x10
                   and x.addr ~= ENEMY + 0x24 then
                    w[#w + 1] = x
                end
            end
            if O_DAMP[mid] or mid == 118 then
                add(ENEMY + 0x20, 1, 6, "ability=DAMP override")
            elseif O_STURDY[mid] then
                add(ENEMY + 0x20, 1, 5, "ability=STURDY override")
            end

            -- volatile 复位
            for i = 0, 3 do
                add(ADDR.statuses3 + i * 4, 4, 0, "statuses3[" .. i .. "]")
            end
            for i = 0, 27 do
                add(ADDR.disable + i * 4, 4, 0, "disableStructs+" .. i)
            end
            add(ADDR.sideStatuses, 2, 0, "sideStatuses[0]")
            add(ADDR.sideStatuses + 2, 2, 0, "sideStatuses[1]")
            for i = 0, 5 do
                add(ADDR.sideTimers + i * 4, 4, 0, "sideTimers+" .. i)
            end
            add(ADDR.weather, 2, 0, "weather=0")
            for i = 0, 11 do
                add(ADDR.wishFuture + i * 4, 4, 0, "wishFuture+" .. i)
            end
            add(ADDR.lastPrinted, 4, 0, "lastPrintedMoves0")
            add(ADDR.lastPrinted + 4, 4, 0, "lastPrintedMoves1")
            add(ADDR.lastMoves, 4, 0, "lastMoves0")
            add(ADDR.lastMoves + 4, 4, 0, "lastMoves1")
            add(ADDR.lockedMoves, 4, 0, "lockedMoves0")
            add(ADDR.lockedMoves + 4, 4, 0, "lockedMoves1")

            -- 队伍 2~6 号 HP：平时恢复存档值；挥指/接棒临时写 0
            for i = 1, 5 do
                local hp = O_PARTY0[mid] and 0 or ORIG_HP[i + 1]
                add(PARTY + i * 0x64 + 0x56, 2, hp, "party" .. (i + 1) .. ".hp=" .. hp)
            end
            add(RNG, 4, RNG_SEED, "pin RNG")
            return w
        end

        local BATTLE_N = 0
        local function enter_battle()
            BATTLE_N = BATTLE_N + 1
            local p = string.format("b%d", BATTLE_N)
            if BATTLE_N == 1 then
                L.open_menu_at(api, L.MENU.POKEMON)
            else
                -- 战斗结束后开始菜单光标记忆在上次选中的「宝可梦」项，直接 START→A
                api.tap("START", 4, 60)
            end
            api.tap("A", 4, 90)
            api.burst(p .. "_party", 6, 6)
            for _ = 1, 5 do api.tap("DOWN", 4, 26) end
            api.tap("A", 4, 70)
            api.tap("A", 4, 70)
            api.burst(p .. "_cast", 8, 6)
            api.await{ any_of = { 0x0000, 0xBF40 }, timeout = 1500, tag = "battle" }
            api.burst(p .. "_trans", 16, 8)
            api.shot(p .. "_in")
            api.tap("A", 4, 40)
            api.burst(p .. "_intro1", 10, 8)
            api.poke(enemy_writes(p .. "_intro"))
            for i = 2, 3 do
                api.tap("A", 4, 40)
                api.burst(string.format("%s_intro%d", p, i), 10, 8)
            end
            api.tap("B", 4, 40)
            api.shot(p .. "_menu")
            api.poke(enemy_writes(p .. "_menu"))
        end

        local MOVE_LIST = {}
        local envm = os.getenv("BOT_MOVES")
        if envm and envm ~= "" then
            for tok in envm:gmatch("[%d]+") do
                MOVE_LIST[#MOVE_LIST + 1] = tonumber(tok)
            end
        else
            for m = 1, 354 do MOVE_LIST[#MOVE_LIST + 1] = m end
        end

        L.preamble(api)
        api.shot("mv_start")

        local word = (SPECIES << 16) | ((LEVEL & 0xFF) << 8) | (LEVEL & 0xFF)
        local wt = {}
        for i = 0, 11 do
            wt[#wt + 1] = { addr = WILD + i * 4, width = 4, value = word, note = "slot" .. i }
        end
        api.pokecart(wt)

        enter_battle()

        for _, mid in ipairs(MOVE_LIST) do
            local tag = string.format("m%03d", mid)
            api.poke(move_writes(mid, tag))
            api.tap("A", 4)
            await16(CTRL, MOVE_MENU_VAL, 600, tag .. "_movelist")
            api.tap("A", 4)
            local stop_addr, stop_val = CTRL, MENU_VAL
            if O_END[mid] then
                stop_addr, stop_val = 0x04000000, 0x7F60
            end
            api.S[#api.S + 1] = {
                act = "capture_until", name = tag, n = 8000,
                addr = stop_addr, value = stop_val,
                win = WIN, state_off = SOFF, idx_off = IOFF, gstr = GSTR,
                gap = 20, hold = 4, max_shots = SHOTS[mid] or 1,
                rng_addr = RNG, rng_value = RNG_SEED,
            }
            if O_END[mid] then
                api.wait(180)
                api.shot(tag .. "_after_end")
                enter_battle()
            end
        end

        api.shot("mv_end")
        return api.S
    end,
})
