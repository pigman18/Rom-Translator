-- ============================================================================
-- profile.lua — 美日红蓝宝石 4 套运行配置（地址/画面值）
--
-- key = ruby_jp / ruby_us / sapphire_jp / sapphire_us
-- 注意：run.py 按**每一侧 ROM**选 profile；origin=日版、translated=美版汉化时
-- 两侧可以拿到不同 profile。场景里不再写 GAME/IS_US 分支。
--
-- 现有地址全部由 move_use_texts 实测值归并；新增场景只读取自己需要的字段。
-- ============================================================================

local function make(wild, region)
    local us = region == "us"
    local shift = us and 0 or 0x2A0
    return {
        wild = wild,
        battle_mons = us and 0x02024A80 or 0x020247E0,
        battler_controller = us and 0x03004330 or 0x03004260,
        menu_val = us and 0xC099 or 0x9321,
        move_menu_val = us and 0xC68D or 0x98FD,
        battle_window = us and 0x03004210 or 0x03004170,
        battle_window_state_off = us and 0x16 or 0x04,
        battle_window_index_off = us and 0x1E or 0x14,
        battle_display_string = us and 0x020238CC or 0x0202362C,
        player_party = us and 0x03004360 or 0x03004290,
        rng = 0x03004818,
        rng_seed = 0x0000AAAA,
        statuses3 = 0x02024C98 - shift,
        disable_structs = 0x02024CA8 - shift,
        side_statuses = 0x02024C7A - shift,
        side_timers = 0x02024C80 - shift,
        weather = 0x02024DB8 - shift,
        wish_future = 0x02024DBC - shift,
        last_printed_moves = 0x02024C2C - shift,
        last_moves = 0x02024C34 - shift,
        locked_moves = 0x02024C54 - shift,
    }
end

return {
    ruby_jp = make(0x08378BD0, "jp"),
    ruby_us = make(0x0839CD38, "us"),
    sapphire_jp = make(0x08378BC8, "jp"),
    sapphire_us = make(0x0839CB80, "us"),
}
