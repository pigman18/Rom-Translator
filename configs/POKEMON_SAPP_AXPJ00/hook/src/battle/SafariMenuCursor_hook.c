/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档12（同步Ruby 129）: Safari 分支：光标左列 col18/右列 col23、行 35/37，箭头 `tile_base+1/+2`，清格写 `0x1016`；信息框用本地 7×64B canvas 填 `0x22` 调 `RenderTextHandleBold`，行 1 无 `FC 02 02` 时补前缀，行 2 拼「剩余+数量+个」；非 Safari 保持原逻辑。
 */
/* Safari (狩猎地带) 战斗四格选项菜单中文字形布局适配。
 *
 * 根因（2026-12-21 GDB 写监视实测）：我方旧补丁把 Safari 菜单正文 left 改为 18
 * （tile 列 18 起笔），并把四格光标硬编码到列 17 / 28 / 26：
 *   - 列 17 是窗口左边框（底色为边框 tile 0x1015），光标写入 0x0001/0x0002
 *     直接覆盖边框，选中「精灵球」「靠近」时箭头压在边框上不明显；
 *   - 右列两个光标被放到文字后（树果块右侧列 28、逃跑右侧列 26）并水平翻转
 *     （0x0401/0x0402），且随译文右列错位 4px，光标与文字不统一。
 *
 * 修法（游戏侧排版，不改字号、不缩字、不改译文数据之外的绘制流程）：
 *  - 恢复原版 Safari 菜单正文 left=19（0x0812699E 不改，x=152 起笔）；
 *  - 译文按美版汉化参考改为「扔球  宝可块\n靠近  逃走」（2 个 8px 空格对齐，
 *    两行右列均从 x=192 起，3 字「宝可块」结束于 x=227，仍在窗口内）；
 *  - 仅 Safari 战斗（gBattleTypeFlags & 0x80）把四格光标放到正文前的空列：
 *    左列 col18（原版列）、右列 col23（原版列 24 左移 1 tile，让出 12px 字宽）；
 *    四格统一使用原版 ▶ 箭头 tile_base+1/+2，不翻转；清格统一还原 0x1016；
 *  - 非 Safari 战斗（普通战斗主菜单等）原样保留原函数行为。
 * ARCH: 根因=旧Safari补丁left=18与光标硬编码列17/28/26覆盖左边框且右列错位; 已修根因=恢复left=19与正文前光标列18/23、右列按美版译文用2空格对齐，不改共享渲染器
 */
#include "game.h"

static volatile uint16_t *vram_u16(uint32_t addr)
{
    return (volatile uint16_t *)(uintptr_t)addr;
}

static void safari_write_pair(uint32_t row, uint32_t col,
                              uint16_t upper, uint16_t lower)
{
    uint32_t addr = 0x0600C000u + (row * 32u + col) * 2u;

    vram_u16(addr)[0] = upper;
    vram_u16(addr + 0x40u)[0] = lower;   /* 下一 tilemap 行（+32 u16） */
}

static uint32_t cursor_slot_offset(uint32_t idx)
{
    return (idx & 1u) * 12u + ((idx & 2u) >> 1) * 128u;
}

/* 原版 0x0802B828：清掉指定四格光标格的背景/还原。 */
void SafariMenu_CursorClear_C(uint32_t idx)
{
    if ((*(volatile uint16_t *)(uintptr_t)ADDR_BATTLE_TYPE_FLAGS & 0x0080u) != 0u) {
        switch (idx & 3u) {
        case 0u:
            safari_write_pair(35u, 18u, 0x1016u, 0x1016u);
            break;
        case 1u:
            safari_write_pair(35u, 23u, 0x1016u, 0x1016u);
            break;
        case 2u:
            safari_write_pair(37u, 18u, 0x1016u, 0x1016u);
            break;
        default:
            safari_write_pair(37u, 23u, 0x1016u, 0x1016u);
            break;
        }
        return;
    }

    {
        uint32_t off = cursor_slot_offset(idx);
        vram_u16(0x0600C8E4u + off)[0] = 0x1016u;
        vram_u16(0x0600C924u + off)[0] = 0x1016u;
    }
}

/* 原版 0x0802B7F0：在指定四格光标格画箭头。 */
void SafariMenu_CursorDraw_C(uint32_t idx, uint32_t tile_base)
{
    uint16_t upper = (uint16_t)(tile_base + 1u);
    uint16_t lower = (uint16_t)(tile_base + 2u);

    if ((*(volatile uint16_t *)(uintptr_t)ADDR_BATTLE_TYPE_FLAGS & 0x0080u) != 0u) {
        switch (idx & 3u) {
        case 0u:
            safari_write_pair(35u, 18u, upper, lower);
            break;
        case 1u:
            safari_write_pair(35u, 23u, upper, lower);
            break;
        case 2u:
            safari_write_pair(37u, 18u, upper, lower);
            break;
        default:
            safari_write_pair(37u, 23u, upper, lower);
            break;
        }
        return;
    }

    {
        uint32_t off = cursor_slot_offset(idx);
        vram_u16(0x0600C8E4u + off)[0] = upper;
        vram_u16(0x0600C924u + off)[0] = lower;
    }
}

/* ============================================================================
 * Safari 战斗信息框（狩猎球 / 剩余数量）——按第三方 0.6 的显示位置重做。
 *
 * 原版两个函数（0x08042B14 行1、0x08042C44 行2）固定按 7 列×16px 单元拷贝：
 *   - 行1：cell rows0..7 → box 顶部边框 row0 tile；rows8..15 → 文字 row1 tile
 *   - 行2：cells rows8..15 → 文字 row3 tile（只拷 1 个 tile 行）
 * 我们的 Small 中文字形墨迹在 cell rows6..15（10 行：9 行主墨 + 1 行阴影），
 * 比 JP 小字形 rows8..15 高 2 行，因此原版固定分区会裁掉顶部 2 行；同时中文
 * 短串只有 4~6 列，固定拷 7 列会把未渲染列的残留字模带进 OAM。
 *
 * 重做后的绘制（只写字形实际覆盖的 OAM tiles，其余保持 box 底图）：
 *   - 行1：把 cell rows6..13 写入 row1 tile（8 行），rows14..15 写入 row2
 *     gap tile 的 rows0..1（行1 的第 9-10 行），row0 边框 tile 写 elem 0x2B
 *     32B；不再改写文字主体以外的 row2 rows2..7；
 *   - 行2：把 cell rows6..7 写入 row2 gap tile 的 rows6..7，rows8..15 写入
 *     row3 tile；不再拷贝固定 7 列里的未渲染列；
 *   - 行1 若译文缺少 FC 02 02 前缀，在本地串上补上背景色（原版串自带），
 *     避免 box 背景透明透出战斗底图；
 *   - 每次在本地 7×64B canvas 先铺背景色 2（0x22），RenderTextHandleBold 渲染；
 *     行宽按实际 Small 步进计算（F7=10px、PCS=8px、控制码跳过），只用于决定
 *     有效列；OAM 目标 tile 公式与原版一致。
 * ARCH: 根因=0x08042B14/0x08042C44 固定7列+32B装饰覆盖 Small 字形 rows6..15 且中文短串带入未渲染列残留，行1译文缺 FC0202 背景色; 已修根因=按第三方参考把字形分写到 row1/row2 与 row2/row3 tiles，保留 box 底图与其余像素，行1本地补背景色
 * ========================================================================== */

#define SAFARI_INFO_COLS     7u
#define SAFARI_CELL_BYTES    64u
#define SAFARI_BG_BYTE       0x22u   /* 4bpp 调色板索引 2（米白） */

static const uint8_t *safari_text_with_bg(const uint8_t *src,
                                          uint8_t *tmp, uint32_t cap)
{
    uint32_t i = 0u, n = 0u;

    if (!src)
        return src;
    if (src[0] == 0xFCu && src[1] == 0x02u && src[2] == 0x02u)
        return src;
    tmp[n++] = 0xFCu;
    tmp[n++] = 0x02u;
    tmp[n++] = 0x02u;
    while (n + 2u < cap && i < 0xFFu && src[i] != 0xFFu)
        tmp[n++] = src[i++];
    tmp[n++] = 0xFFu;
    return tmp;
}

static void safari_vram_write(uint32_t vram_addr, const uint8_t *src,
                              uint32_t nbytes)
{
    volatile uint32_t *dst = (volatile uint32_t *)(uintptr_t)vram_addr;
    uint32_t i;

    for (i = 0u; i < nbytes; i += 4u) {
        uint32_t w = (uint32_t)src[i]
                   | ((uint32_t)src[i + 1u] << 8)
                   | ((uint32_t)src[i + 2u] << 16)
                   | ((uint32_t)src[i + 3u] << 24);

        dst[i >> 2] = w;
    }
}

static uint32_t safari_sprite_addr(uint32_t a)
{
    return ADDR_SAFARI_SPRITES_BASE + (a & 0xFFu) * 68u;
}

static uint32_t safari_tile_num(uint32_t a)
{
    return (uint32_t)(*(const volatile uint16_t *)(uintptr_t)
                      (safari_sprite_addr(a) + 4u)) & 0x3FFu;
}

static void safari_canvas_init(uint8_t *canvas)
{
    uint32_t i;

    for (i = 0u; i < SAFARI_INFO_COLS * SAFARI_CELL_BYTES; ++i)
        canvas[i] = SAFARI_BG_BYTE;
}

static void safari_render_canvas(uint8_t *canvas, const uint8_t *text)
{
    ((void (*)(uint8_t *, const uint8_t *))
     (ADDR_RENDER_TEXT_HANDLE_BOLD | 1u))(canvas, text);
}

static void safari_draw_line1(uint32_t a)
{
    uint32_t canvas_w[SAFARI_INFO_COLS * SAFARI_CELL_BYTES / 4u];
    uint8_t *canvas = (uint8_t *)(void *)canvas_w;
    uint8_t tmp[64];
    const uint8_t *raw =
        *(const uint8_t * const *)(uintptr_t)ADDR_SAFARI_BALLS_PTR_SITE;
    const uint8_t *text = safari_text_with_bg(raw, tmp, sizeof(tmp));
    const uint8_t *deco =
        ((const uint8_t *(*)(uint32_t))
         (ADDR_GET_HEALTHBOX_ELEMENT_GFX_PTR | 1u))(0x2Bu);
    uint32_t tile_num = safari_tile_num(a);
    uint32_t c;

    safari_canvas_init(canvas);
    safari_render_canvas(canvas, text);

    for (c = 0u; c < SAFARI_INFO_COLS; ++c) {
        uint32_t r7 = 3u + c;
        uint32_t off = (r7 & 7u) + ((r7 >> 3) * 64u);
        uint32_t border_tile = tile_num + off;
        uint32_t text_tile = tile_num + 8u + off;
        uint32_t gap_tile = tile_num + 16u + off;

        /* box 顶部边框（与原版 elem 0x2B 相同；清理 JP 假名浊点等旧装饰） */
        safari_vram_write(ADDR_OBJ_VRAM0 + border_tile * 32u, deco, 32u);
        /* 行1 文字：rows6..13 → row1 tile */
        safari_vram_write(ADDR_OBJ_VRAM0 + text_tile * 32u,
                          canvas + c * SAFARI_CELL_BYTES + 24u, 32u);
        /* 行1 剩余 rows14..15 → gap tile 的 rows0..1（保留 rows2..7） */
        safari_vram_write(ADDR_OBJ_VRAM0 + gap_tile * 32u,
                          canvas + c * SAFARI_CELL_BYTES + 56u, 8u);
    }
}

static void safari_build_line2_text(uint8_t *dst)
{
    const uint8_t *left =
        *(const uint8_t * const *)(uintptr_t)ADDR_SAFARI_BALLS_LEFT_PTR_SITE;
    const uint8_t *suffix =
        *(const uint8_t * const *)(uintptr_t)ADDR_SAFARI_SUFFIX_PTR_SITE;
    uint8_t *p;

    p = ((uint8_t *(*)(uint8_t *, const uint8_t *))
         (ADDR_STRING_COPY | 1u))(dst, left);
    p = ((uint8_t *(*)(uint8_t *, uint32_t, uint32_t, uint32_t))
         (ADDR_CONVERT_INT_LOW | 1u))(
             p, (uint32_t)(*(const volatile uint8_t *)(uintptr_t)
                           ADDR_NUM_SAFARI_BALLS), 1u, 2u);
    p = ((uint8_t *(*)(uint8_t *, const uint8_t *))
         (ADDR_STRING_APPEND_LOW | 1u))(p, suffix);
    (void)p;
}

static void safari_draw_line2(uint32_t a)
{
    uint32_t canvas_w[SAFARI_INFO_COLS * SAFARI_CELL_BYTES / 4u];
    uint8_t *canvas = (uint8_t *)(void *)canvas_w;
    uint8_t *dst = (uint8_t *)(uintptr_t)ADDR_DISPLAYED_STRING_BATTLE;
    uint8_t tmp[64];
    const uint8_t *text;
    uint32_t tile_num = safari_tile_num(a);
    uint32_t c;

    safari_build_line2_text(dst);
    text = safari_text_with_bg((const uint8_t *)dst, tmp, sizeof(tmp));
    safari_canvas_init(canvas);
    safari_render_canvas(canvas, text);

    for (c = 0u; c < SAFARI_INFO_COLS; ++c) {
        uint32_t r4 = 4u + c;
        uint32_t off = (r4 & 7u) + ((r4 >> 3) * 64u);
        uint32_t text_tile = tile_num + 24u + off;
        uint32_t gap_tile = text_tile - 8u;

        /* 行2 顶部 rows6..7 → gap tile 的 rows6..7（保留 rows0..5） */
        safari_vram_write(ADDR_OBJ_VRAM0 + gap_tile * 32u + 24u,
                          canvas + c * SAFARI_CELL_BYTES + 24u, 8u);
        /* 行2 文字：rows8..15 → row3 tile */
        safari_vram_write(ADDR_OBJ_VRAM0 + text_tile * 32u,
                          canvas + c * SAFARI_CELL_BYTES + 32u, 32u);
    }
}

void SafariInfo_Line1_Draw_C(uint32_t a)
{
    safari_draw_line1(a);
}

void SafariInfo_Line2_Draw_C(uint32_t a)
{
    safari_draw_line2(a);
}
