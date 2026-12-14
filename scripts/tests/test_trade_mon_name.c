/* Host unit test for Trade Center party-list nickname matching.
 *
 * Runs the real matching/copy code from
 *   configs/POKEMON_RUBY_AXVJ00/hook/src/common/MonName.c
 * with fixture tables, so the test needs no GBA memory.
 *
 * Build/run (from repo root):
 *   clang -std=c11 -Wall -Wextra -I configs/POKEMON_RUBY_AXVJ00/hook/src \
 *     scripts/tests/test_trade_mon_name.c \
 *     configs/POKEMON_RUBY_AXVJ00/hook/src/common/MonName.c \
 *     configs/POKEMON_RUBY_AXVJ00/hook/src/trade/TradeMonName_hook.c \
 *     -o work/_test/trade_mon_name_test.exe
 *   work/_test/trade_mon_name_test.exe
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

extern const uint8_t *MonName_ReverseLookupJpPrefix(
    const uint8_t *p,
    const uint8_t *jp_table,
    const uint8_t *cn_table,
    unsigned count,
    unsigned jp_stride,
    unsigned cn_stride,
    const uint8_t *egg_name);

extern unsigned TradeMonName_CopyCn(uint8_t *buf, unsigned cap, const uint8_t *src);

extern unsigned TradeMonName_ReplaceIntoCore(
    const uint8_t *src, uint8_t *dst, unsigned cap,
    const uint8_t *jp_table, const uint8_t *cn_table,
    unsigned count, unsigned jp_stride, unsigned cn_stride,
    const uint8_t *egg_name);

#define CHECK(cond, msg)                                              \
    do {                                                              \
        if (!(cond)) {                                                \
            printf("FAIL %s:%d %s\n", __FILE__, __LINE__, (msg));     \
            return 1;                                                 \
        }                                                             \
    } while (0)

/* JP stride 6, index 0 unused (matches the game table convention). */
static const uint8_t jp[6][6] = {
    {0x00, 0x00, 0x00, 0x00, 0x00, 0x00},
    {0x78, 0x8C, 0xAE, 0x95, 0xFF, 0xFF},       /* 1: short name */
    {0x78, 0x8C, 0xAE, 0x95, 0x7E, 0xFF},       /* 2: same prefix, longer */
    {0x9C, 0x56, 0x61, 0x85, 0x53, 0xFF},       /* 3: ピカチュウ */
    {0x5A, 0x95, 0x77, 0xFF, 0xFF, 0xFF},       /* 4: コドラ */
    {0x60, 0x6F, 0x8B, 0xFF, 0xFF, 0xFF},       /* 5: タマゴ */
};

static const uint8_t cn[6][24] = {
    {0},
    {0xF7, 0x00, 0x11, 0x11, 0xFF},
    {0xF7, 0x00, 0x22, 0x22, 0xFF},
    /* Three glyphs: 12 bytes + FF = 13. */
    {0xF7, 0x00, 0x33, 0x33, 0xF7, 0x00, 0x34, 0x34,
     0xF7, 0x00, 0x35, 0x35, 0xFF},
    {0xF7, 0x00, 0x44, 0x44, 0xFF},
    /* Five glyphs: 20 bytes + FF = 21. */
    {0xF7, 0x00, 0x02, 0xEE, 0xF7, 0x00, 0x0C, 0x3C,
     0xF7, 0x00, 0x0A, 0x01, 0xF7, 0x00, 0x0A, 0x02,
     0xF7, 0x00, 0x0A, 0x03, 0xFF},
};

static const uint8_t egg[] = {0xF7, 0x00, 0x02, 0xEE, 0xFF};

static const uint8_t *lookup(const uint8_t *p)
{
    return MonName_ReverseLookupJpPrefix(
        p, (const uint8_t *)jp, (const uint8_t *)cn, 6u, 6u, 24u, egg);
}

static int test_exact_name(void)
{
    static const uint8_t p[] = {0x9C, 0x56, 0x61, 0x85, 0x53, 0xFF};
    CHECK(lookup(p) == cn[3], "exact name");
    return 0;
}

static int test_name_with_level_suffix(void)
{
    /* ピカチュウ + "/Lv36": suffix follows the name in the game buffer. */
    static const uint8_t p[] = {
        0x9C, 0x56, 0x61, 0x85, 0x53, 0xBA, 0xC6, 0xEA, 0x33, 0x36, 0xFF};
    CHECK(lookup(p) == cn[3], "name with /Lv suffix");
    return 0;
}

static int test_longest_prefix_wins(void)
{
    /* Longer species name must win over the shorter prefix. */
    static const uint8_t longer[] = {
        0x78, 0x8C, 0xAE, 0x95, 0x7E, 0xBA, 0xC6, 0xEA, 0x33, 0x36, 0xFF};
    CHECK(lookup(longer) == cn[2], "longest prefix wins");
    /* The short name alone still maps to its own entry. */
    static const uint8_t shorter[] = {
        0x78, 0x8C, 0xAE, 0x95, 0xBA, 0xC6, 0xEA, 0x33, 0x36, 0xFF};
    CHECK(lookup(shorter) == cn[1], "short prefix maps");
    return 0;
}

static int test_egg_with_suffix(void)
{
    static const uint8_t p[] = {0x60, 0x6F, 0x8B, 0xBA, 0xC6, 0xEA, 0x35, 0xFF};
    CHECK(lookup(p) == egg, "egg with /Lv suffix");
    return 0;
}

static int test_custom_nickname_untouched(void)
{
    static const uint8_t p[] = {'A', 'B', 'C', 0xFF};
    CHECK(lookup(p) == 0, "custom nickname returns 0");
    return 0;
}

static int test_copy_stops_at_ff(void)
{
    uint8_t buf[24];
    memset(buf, 0xAA, sizeof(buf));
    unsigned n = TradeMonName_CopyCn(buf, sizeof(buf), cn[3]);
    CHECK(n == 13u, "3-glyph copy length");
    CHECK(buf[12] == 0xFF, "terminator written");
    CHECK(buf[13] == 0xAA, "buffer past terminator untouched");
    return 0;
}

static int test_copy_five_glyphs(void)
{
    uint8_t buf[24];
    memset(buf, 0xAA, sizeof(buf));
    unsigned n = TradeMonName_CopyCn(buf, sizeof(buf), cn[5]);
    CHECK(n == 21u, "5-glyph copy length");
    CHECK(buf[20] == 0xFF, "5-glyph terminator");
    CHECK(buf[21] == 0xAA, "5-glyph buffer tail untouched");
    return 0;
}

static int test_copy_respects_cap(void)
{
    uint8_t buf[8];
    memset(buf, 0xAA, sizeof(buf));
    unsigned n = TradeMonName_CopyCn(buf, 8u, cn[3]);
    CHECK(n == 8u, "copy clamps to capacity");
    CHECK(buf[7] == 0xFF, "clamped copy still terminated");
    return 0;
}

static int test_replace_into_writes_translation(void)
{
    static const uint8_t jp_name[] = {
        0x9C, 0x56, 0x61, 0x85, 0x53, 0xBA, 0xC6, 0xEA, 0x33, 0x36, 0xFF};
    uint8_t dst[24];
    memset(dst, 0xAA, sizeof(dst));
    CHECK(TradeMonName_ReplaceIntoCore(
              jp_name, dst, sizeof(dst),
              (const uint8_t *)jp, (const uint8_t *)cn, 6u, 6u, 24u, egg) == 1u,
          "replace-into reports a hit");
    CHECK(dst[0] == 0xF7 && dst[12] == 0xFF, "replace-into bytes");
    CHECK(dst[13] == 0xAA, "replace-into tail untouched");
    return 0;
}

static int test_replace_into_unmatched_leaves_dst(void)
{
    static const uint8_t custom[] = {'X', 'Y', 0xFF};
    uint8_t dst[24];
    memset(dst, 0xAA, sizeof(dst));
    CHECK(TradeMonName_ReplaceIntoCore(
              custom, dst, sizeof(dst),
              (const uint8_t *)jp, (const uint8_t *)cn, 6u, 6u, 24u, egg) == 0u,
          "replace-into reports a miss");
    CHECK(dst[0] == 0xAA, "untouched destination");
    return 0;
}

int main(void)
{
    if (test_exact_name() || test_name_with_level_suffix() ||
        test_longest_prefix_wins() || test_egg_with_suffix() ||
        test_custom_nickname_untouched() || test_copy_stops_at_ff() ||
        test_copy_five_glyphs() || test_copy_respects_cap() ||
        test_replace_into_writes_translation() ||
        test_replace_into_unmatched_leaves_dst())
        return 1;
    printf("PASS trade mon name\n");
    return 0;
}
