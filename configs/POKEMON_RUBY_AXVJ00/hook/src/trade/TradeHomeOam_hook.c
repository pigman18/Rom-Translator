/* Trade Center homepage: private EWRAM OBJ text buffers only.
 *
 * The Japanese glyphs originate in a shared ROM font, but this screen copies
 * them into 13 private 256-byte buffers before LoadSpriteSheet.  Replace only
 * those copies, after rendering and before the sheets are created.
 * No shared ROM tiles, palette, OAM attributes, save data, clearing or padding.
 */
#include <stdint.h>

#define TRADE_TILE_BUFFERS 0x0201D000u
#define TRADE_BUFFER_SIZE  0x100u

extern const uint8_t TradeHomeCancelTiles[];
extern const uint8_t TradeHomePromptTiles[];
extern const uint8_t TradeHomeTrainerYukiTiles[];

static void TradeHome_Copy256(uint32_t dst_addr, const uint8_t *src)
{
    volatile uint8_t *dst = (volatile uint8_t *)(uintptr_t)dst_addr;
    unsigned i;
    for (i = 0u; i < TRADE_BUFFER_SIZE; ++i)
        dst[i] = src[i];
}

void TradeHomeOam_Apply(void)
{
    unsigned i;

    /* Current linked saves both use the preset ユウキ -> 祐树.  The remaining
     * name buffers stay untouched; custom/other preset names are not rewritten
     * into save data or into adjacent OBJ buffers by this hook. */
    TradeHome_Copy256(TRADE_TILE_BUFFERS + 0u * TRADE_BUFFER_SIZE,
                      TradeHomeTrainerYukiTiles);
    TradeHome_Copy256(TRADE_TILE_BUFFERS + 3u * TRADE_BUFFER_SIZE,
                      TradeHomeTrainerYukiTiles);

    /* やめる -> 取消. */
    TradeHome_Copy256(TRADE_TILE_BUFFERS + 6u * TRADE_BUFFER_SIZE,
                      TradeHomeCancelTiles);

    /* ポケモンを えらんでください -> 请选择宝可梦.
     * Four visible 32x16 sprites; the final transparent placeholder buffers
     * and their OBJ attributes are deliberately left alone. */
    for (i = 0u; i < 4u; ++i) {
        TradeHome_Copy256(TRADE_TILE_BUFFERS + (8u + i) * TRADE_BUFFER_SIZE,
                          TradeHomePromptTiles + i * TRADE_BUFFER_SIZE);
    }
}
