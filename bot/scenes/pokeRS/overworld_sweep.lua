-- ============================================================================
-- overworld_sweep.lua — 背包/队伍/摘要/遇敌合并场景
-- 合并：bag + bag_pockets + pokemon_menu + summary_type_icons +
--       contest_status_roundtrip + summary_pokerus + battle_already_out
--
-- 默认存档：同内容 d920fb694a（Ruby bag.sav / Sapphire summary_status_icons.sav）。
-- 顺序：背包使用/口袋 → 队伍动作/摘要 → 摘要图标/状态往返 → 宝可病毒 → 遇敌已在场（末段，停在战斗内）。
-- ============================================================================
local L = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/_lib.lua")
local P = dofile((os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
                 .. "/scenes/pokeRS/profile.lua")

local function make_games()
    local games = {}
    for _, key in ipairs({ "ruby_jp", "ruby_us", "sapphire_jp", "sapphire_us" }) do
        games[key] = {
            summary_action_downs = 0,
            player_party = P[key].player_party,
        }
    end
    return games
end

return L.define_scene({
    games = make_games(),
    build = function(api, cfg)
        local function body_bag(api)
            api.burst("bag_enter", 10, 6)
            api.shot("bag_open")

            -- ── ⓪ 列表内光标下移：盯底边 ×N 残影 / 乱码条 ───────────────────────────
            for i = 1, 6 do
                api.tap("DOWN", 4, 28)
                api.burst(string.format("bag_cur_dn%d_f", i), 8, 4)
                api.shot(string.format("bag_cur_dn%d", i))
            end
            for _ = 1, 6 do api.tap("UP", 4, 12) end
            api.burst("bag_cur_top_f", 6, 4)
            api.shot("bag_cur_top")

            -- ── ① 第 1 项「学习装置」→ 子菜单 ───────────────────────────────────────
            api.tap("A", 4, 45)
            api.burst("bag_item_menu_in", 8, 6)
            api.shot("bag_item_menu")

            -- ── ② 「使用」第 1 页 ───────────────────────────────────────────────────
            api.tap("A", 4, 45)
            api.burst("bag_use_p1_f", 12, 6)
            api.shot("bag_use_p1")

            -- ── ③ `\p` 第 2 页（「用！」/ 用户「用栏」）──────────────────────────────
            api.tap("A", 4, 45)
            api.burst("bag_use_p2_f", 16, 5)
            api.shot("bag_use_p2")

            -- ── ④ 关对话框 ─────────────────────────────────────────────────────────
            api.tap("A", 4, 45)
            api.burst("bag_use_closed_f", 10, 6)
            api.shot("bag_use_closed")

            -- ── ⑤ 子菜单逐项 ───────────────────────────────────────────────────────
            api.tap("A", 4, 45)
            api.shot("bag_item_menu_re")
            for i = 2, 4 do
                api.tap("DOWN", 4, 30)
                api.burst(string.format("bag_item_menu%d_f", i), 6, 5)
                api.shot(string.format("bag_item_menu%d", i))
            end
            for _ = 1, 3 do api.tap("UP", 4, 12) end
            api.shot("bag_item_menu_top")

            -- ── ⑥ 取消回列表 ───────────────────────────────────────────────────────
            api.tap("B", 4, 40)
            api.shot("bag_item_menu_closed")

            -- ── ⑦ 口袋切换 ─────────────────────────────────────────────────────────
            for i = 2, 4 do
                api.tap("RIGHT", 4, 40)
                api.burst(string.format("bag_pocket%d_f", i), 10, 6)
                api.shot(string.format("bag_pocket%d", i))
            end
            api.tap("LEFT", 4, 40)
            api.tap("LEFT", 4, 40)
            api.tap("LEFT", 4, 40)
            api.shot("bag_pocket_back")

            -- ── ⑧ 列表下移 + 滚到真正末尾（无红▼；盯上一行数量×残留是否消失）────────
            for i = 1, 6 do
                api.tap("DOWN", 4, 25)
                api.burst(string.format("bag_item%d_f", i + 1), 6, 4)
                api.shot(string.format("bag_item%d", i + 1))
            end
            -- 口袋道具多，多按几次直到末尾；末帧应对齐「无残留×」
            for n = 7, 28 do
                api.tap("DOWN", 4, 20)
                if n % 3 == 0 then
                    api.burst(string.format("bag_scroll_f%d", n), 4, 4)
                end
            end
            api.burst("bag_scroll_end_f", 8, 4)
            api.shot("bag_scroll_end")
        end

        local function body_bag_pockets(api)
            -- 起始口袋（どうぐ）
            api.shot("bag_pockets_00_start")

            -- 向右切：AXVJ 口袋顺序 どうぐ → ボール → わざマシン → きのみ → たいせつなもの
            for i = 1, 6 do
                api.tap("RIGHT", 4, 45)
                api.shot(string.format("bag_pockets_%02d_right", i))
            end

            -- 向左切回，验证循环一致性
            for i = 1, 6 do
                api.tap("LEFT", 4, 45)
                api.shot(string.format("bag_pockets_%02d_left", i))
            end

            api.shot("bag_pockets_99_back_start")
        end

        local function body_pokemon(api)
                    -- 队伍列表（★ Small 字体：宝可梦名）
                    -- 2026-11-03：入口连帧，抓「从菜单淡入到列表定型」的完整过程。
                    -- 单帧只能证明「定型帧长这样」，证明不了中途有没有错位/残影。
                    api.burst("party_enter", 10, 6)
                    api.shot("party_list")

                    -- 光标逐只下移（每只的名字都要画一遍 → 逐个抓重绘）
                    -- 每次移动都连抓 4 帧：选中高亮的过渡帧也是要验收的（残影常出在这里）
                    for i = 1, 5 do
                        api.tap("DOWN", 4, 30)
                        api.burst(string.format("party_sel%d_f", i + 1), 4, 5)
                        api.shot(string.format("party_sel%d", i + 1))
                    end
                    for _ = 1, 5 do api.tap("UP", 4, 15) end
                    api.shot("party_back_top")

                    -- A → DoWhat 菜单（查看能力 / 排序 / 携带物品 / 取消）
                    api.tap("A", 4, 60)
                    api.burst("party_action", 8, 6)
                    api.shot("party_action_menu")

                    -- 默认存档无秘传技，动作菜单首页即「查看能力」；若换有秘传技的存档可在此配置下移行数
                    if (cfg.summary_action_downs or 0) > 0 then
                        for _ = 1, cfg.summary_action_downs do api.tap("DOWN", 4, 20) end
                        api.shot("party_action_on_summary")
                    end

                    -- ★ 选「查看能力」进摘要（能力）页，左右翻页
                    --   为什么必须覆盖：B08 修复把 CHS 字模带放在 BG0 charBase1 的
                    --   0x016E..0x01BF，紧邻能力页合法的字模址 0x168 区，必须验证互不踩踏。
                    api.tap("A", 4, 130)
                    api.burst("summary_enter", 10, 8)
                    api.shot("summary_ability")
                    for i = 2, 4 do
                        api.tap("RIGHT", 4, 45)
                        -- 翻页是整屏重画：连抓 10 帧看旧页字模有没有被带过来
                        api.burst(string.format("summary_tab%d_f", i), 10, 6)
                        api.shot(string.format("summary_tab%d", i))
                    end

                    -- 退回：摘要 → DoWhat → 列表（关队伍菜单由 make_scene 的统一收尾负责）
                    for _ = 1, 2 do api.tap("B", 4, 45) end
                    api.shot("party_again")
                end

        local function body_type_icons(api)
            api.burst("party_enter", 10, 6)
            api.tap("A", 4, 60)
            api.burst("party_action", 8, 6)
            api.tap("A", 4, 130)
            api.burst("summary_enter", 10, 8)
            api.shot("info")

            for i = 1, 2 do
                api.tap("RIGHT", 4, 45)
                api.burst("battle_tab" .. i, 8, 6)
            end
            api.shot("battle_types")

            api.tap("RIGHT", 4, 45)
            api.burst("contest_tab", 8, 6)
            api.shot("contest_types")

            for _ = 1, 2 do api.tap("B", 4, 45) end
        end

        local function body_status_rt(api)
            api.burst("party_enter", 10, 6)
            api.shot("party_list")
            api.tap("A", 4, 60)
            api.burst("party_action", 8, 6)
            api.tap("A", 4, 130)
            api.burst("summary_enter", 10, 8)
            api.shot("info")

            -- page2：对战技能
            for i = 1, 2 do
                api.tap("RIGHT", 4, 45)
                api.burst("battle_tab" .. i, 8, 6)
            end
            api.shot("battle_list_before")
            api.tap("A", 4, 2)
            api.burst("battle_detail", 30, 1)
            api.shot("battle_detail")
            api.tap("B", 4, 30)
            api.burst("battle_list_after", 20, 2)
            api.shot("battle_list_after")

            -- page3：华丽大赛技能
            api.tap("RIGHT", 4, 45)
            api.burst("contest_tab", 8, 6)
            api.shot("contest_list_before")
            api.tap("A", 4, 2)
            api.burst("contest_detail", 30, 1)
            api.shot("contest_detail")
            api.tap("B", 4, 30)
            api.burst("contest_list_after", 20, 2)
            api.shot("contest_list_after")

            for _ = 1, 2 do api.tap("B", 4, 45) end
        end

        local function body_pokerus(api, player_party)
            api.shot("pk_ov")
            api.poke{
                { addr = player_party + 0x44, width = 4, value = 0x2f3e1e2d, note = "pokerus word" },
                { addr = player_party + 0x1C, width = 2, value = 0xD9DB,     note = "checkword" },
            }
            L.open_menu_at(api, L.MENU.POKEMON)
            api.shot("pk_on_item")
            api.tap("A", 4, 60)
            api.burst("pk_party_enter", 10, 6)
            api.shot("pk_party_list")
            api.tap("A", 4, 60)
            api.burst("pk_action", 6, 6)
            api.shot("pk_action")
            api.tap("A", 4, 140)
            api.burst("pk_summary_enter", 10, 8)
            api.shot("pk_summary_info")
            for i = 1, 2 do
                api.tap("RIGHT", 4, 45)
                api.burst("pk_tab" .. i, 8, 6)
                api.shot("pk_tab" .. i)
            end
            for _ = 1, 3 do api.tap("B", 4, 60) end
            api.shot("pk_closed")
        end

        local function body_battle(api)
        api.shot("ov_overworld")

        api.hunt{ dir = "DOWN", x = 68, y = 7, steps = 240, timeout = 120 }

        api.await{ any_of = { 0x0000, 0xBF40 }, timeout = 1200, tag = "battle" }
        api.burst("ao_transition", 10, 5)

        for i = 1, 3 do
            api.tap("A", 4, 40)
            api.burst(string.format("ao_intro%d", i), 6, 5)
        end
        api.shot("ao_menu")

        -- 归一：左上「战斗」（防 intro 后光标漂到别格）
        api.tap("LEFT", 4, 16)
        api.tap("UP", 4, 16)
        api.shot("ao_menu_fight")

        -- DOWN → 「宝可梦」
        api.tap("DOWN", 4, 28)
        api.shot("ao_on_pokemon")
        api.tap("A", 4, 80)
        api.burst("ao_party_enter", 16, 5)
        api.shot("ao_party")

        -- A → 子菜单；再 A →「いれかえる」→ 已在场提示
        api.shot("ao_before_select")
        api.tap("A", 4, 55)
        api.burst("ao_submenu", 10, 4)
        api.shot("ao_submenu_s")
        api.tap("A", 4, 14)
        api.burst("ao_msg_blankish", 28, 3)
        api.shot("ao_msg_1")
        api.burst("ao_msg_print", 20, 4)
        api.shot("ao_msg_2")
        api.burst("ao_msg_done", 14, 5)
        api.shot("ao_msg_final")

        -- 关提示回队伍再试一次
        api.tap("A", 4, 40)
        api.tap("B", 4, 45)
        api.burst("ao_party_again_f", 8, 5)
        api.shot("ao_party_again")
        api.tap("A", 4, 50)
        api.shot("ao_retry_submenu")
        api.tap("A", 4, 12)
        api.burst("ao_retry_msg", 28, 3)
        api.shot("ao_retry_final")
        end

        L.preamble(api)
        api.shot("ov_sweep_start")

        L.make_scene_part(api, L.MENU.BAG, "bag", body_bag)
        L.make_scene_part(api, L.MENU.BAG, "bp", function()
            body_bag_pockets(L.prefix_api(api, "bp_"))
        end)
        L.make_scene_part(api, L.MENU.POKEMON, "pokemon", function()
            body_pokemon(api)
        end)
        L.make_scene_part(api, L.MENU.POKEMON, "sti", function()
            body_type_icons(L.prefix_api(api, "sti_"))
        end)
        L.make_scene_part(api, L.MENU.POKEMON, "csr", function()
            body_status_rt(L.prefix_api(api, "csr_"))
        end)

        body_pokerus(api, cfg.player_party)
        L.exit_to_overworld(api, 5, "pkr_closed")

        body_battle(api)
        return api.S
    end,
})
