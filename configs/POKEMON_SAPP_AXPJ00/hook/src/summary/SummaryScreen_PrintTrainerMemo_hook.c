/* SummaryScreen_PrintTrainerMemo_hook — 能力页训练家备忘。
 *
 * origin（AXVJ @ 0x0809D03C）：
 *   PrintColored(性格名) → 着色缓冲字节数−6 当 tile → 「な」+「せいかく」
 *   → PrintMetLevel(a,b) → Menu_PrintText(地点で であった)
 *
 * 日版无原生 GetStringWidth；F7 按字节当格会把「名」与「性格」撑开。
 * 本钩整函数接管（2026-12-20，文案对齐参考汉化版，整行均无空格）：
 *   行1（单串 FC01 切色）：{性格}的性格，Lv{等级}时（性格名、等级数字高亮）
 *   行2（单串 FC01 切色）：在{地点}相遇。（在/相遇。=正文色；地点红色）
 */
#include "game.h"

typedef void (*menu_print_t)(const uint8_t *str, uint32_t left, uint32_t top);
typedef uint32_t (*fn1_t)(void *mon);
typedef uint32_t (*fn2_t)(void *mon, uint32_t field);
typedef void (*copy_loc_t)(uint8_t *dst, uint32_t loc);

#define OUT_MAX               96u
#define NAME_MAX              48u
#define CHAR_L                0xC6u
#define CHAR_V                0xEAu
#define CHAR_0                0xA1u
/* 日版原版字体 PCS 单字节 0xAD = 句号（与 charmap.py _JP_ORIG_PUNCT 一致）。
 * 旧值 0x37 是已删除的 Sym 标点小库专用字节；Sym 移除后 0x37 在日版原版
 * 字体里是假名，会渲染成「が」。 */
#define CHAR_PERIOD           0xADu
#define MON_DATA_MET_LOCATION 0x23u
#define MON_DATA_MET_LEVEL    0x24u
#define MON_DATA_MET_GAME     0x25u
#define ADDR_GET_NATURE       0x0803C7DCu
#define ADDR_GET_MON_DATA     0x08039F24u
#define ADDR_OT_MATCH_OWNER   0x0809CE54u
#define ADDR_COPY_LOCATION    0x080F6FC0u
#define ADDR_NATURE_NAMES     0x083971CCu
#define ADDR_GSTRING_VAR1     0x0203F800u

#define CHS_XING_HI  0x0Eu
#define CHS_XING_LO  0x5Fu
#define CHS_GE_HI    0x04u
#define CHS_GE_LO    0x5Bu
#define CHS_DE_HI    0x03u
#define CHS_DE_LO    0x0Bu
#define CHS_DOU_HI   0x1Eu
#define CHS_DOU_LO   0x5Eu
#define CHS_SHI_HI   0x0Bu
#define CHS_SHI_LO   0xEDu
#define CHS_ZAI_HI   0x0Fu
#define CHS_ZAI_LO   0xE6u
#define CHS_XIANG_HI 0x0Eu
#define CHS_XIANG_LO 0x0Du
#define CHS_YU_HI    0x0Fu
#define CHS_YU_LO    0xA4u
#define CHS_DAO_HI   0x03u
#define CHS_DAO_LO   0x04u

static void emit_f7(uint8_t *out, unsigned *i, uint8_t hi, uint8_t lo)
{
    if (*i + 4u >= OUT_MAX)
        return;
    out[(*i)++] = 0xF7;
    out[(*i)++] = 0x00;
    out[(*i)++] = hi;
    out[(*i)++] = lo;
}

/* 下标扫描 + 硬上限，避免优化器把「读到 FF」循环证成永真死循环 */
static void emit_pcs(uint8_t *out, unsigned *i, const uint8_t *src)
{
    unsigned n;

    if (!src)
        return;
    for (n = 0u; n < NAME_MAX && *i + 1u < OUT_MAX; n++) {
        uint8_t c = src[n];

        if (c == 0xFFu)
            return;
        if (c == 0xF7u && n + 3u < NAME_MAX && src[n + 1u] == 0x00u &&
            *i + 4u < OUT_MAX) {
            out[(*i)++] = 0xF7;
            out[(*i)++] = 0x00;
            out[(*i)++] = src[n + 2u];
            out[(*i)++] = src[n + 3u];
            n += 3u;
        } else {
            out[(*i)++] = c;
        }
    }
}

static unsigned udiv(unsigned n, unsigned d)
{
    unsigned q = 0u;

    if (d == 0u)
        return 0u;
    while (n >= d) {
        n -= d;
        q++;
    }
    return q;
}

static unsigned umod(unsigned n, unsigned d)
{
    if (d == 0u)
        return 0u;
    while (n >= d)
        n -= d;
    return n;
}

static void finish(uint8_t *out, unsigned *i)
{
    if (*i < OUT_MAX)
        out[*i] = 0xFF;
    else
        out[OUT_MAX - 1u] = 0xFF;
}

/*
 * 中文 PrintNextChar：FC01=前景 C（备忘 BG0 用 pal15）。
 *   C=1 → (72,72,72) 正文；C=2 → (248,0,0) 高亮（对齐 origin 亮红像素）。
 * 两行各自整串一次 Menu_PrintText、串内 FC01 切色（2026-12-20 bot 帧实测无邻列染色）。
 */
#define FG_BODY  0x01u
#define FG_HI    0x02u

static void emit_fg(uint8_t *out, unsigned *i, uint8_t color)
{
    if (*i + 3u >= OUT_MAX)
        return;
    out[(*i)++] = 0xFC;
    out[(*i)++] = 0x01;
    out[(*i)++] = color;
}

/* 行1：{性格}的性格，Lv{等级}时 —— 整串一次 Menu_PrintText，FC01 切色：
 * 性格名高亮、等级数字高亮，其余正文色。with_level=0 时只印「{性格}的性格」
 * （用于交换/命中注定时 line2 直接跟完整短语）。 */
static void print_nature_line(menu_print_t print, void *mon, uint32_t left,
                              uint32_t top, int with_level, uint32_t level)
{
    uint8_t out[OUT_MAX];
    unsigned i = 0u;
    uint32_t nature;
    const uint32_t *table;
    const uint8_t *name;
    fn1_t get_nature = (fn1_t)(ADDR_GET_NATURE | 1u);

    nature = get_nature(mon) & 0xFFu;
    table = (const uint32_t *)ADDR_NATURE_NAMES;
    name = (const uint8_t *)table[nature];

    emit_fg(out, &i, FG_HI);
    emit_pcs(out, &i, name);
    emit_fg(out, &i, FG_BODY);
    emit_f7(out, &i, CHS_DE_HI, CHS_DE_LO);
    emit_f7(out, &i, CHS_XING_HI, CHS_XING_LO);
    emit_f7(out, &i, CHS_GE_HI, CHS_GE_LO);
    if (with_level) {
        unsigned hundreds;
        unsigned tens;
        unsigned ones;

        if (level == 0u)
            level = 5u;
        hundreds = udiv(level, 100u);
        tens = udiv(umod(level, 100u), 10u);
        ones = umod(level, 10u);
        emit_f7(out, &i, CHS_DOU_HI, CHS_DOU_LO);
        if (i + 1u < OUT_MAX)
            out[i++] = CHAR_L;
        if (i + 1u < OUT_MAX)
            out[i++] = CHAR_V;
        emit_fg(out, &i, FG_HI);
        if (hundreds != 0u && i + 1u < OUT_MAX)
            out[i++] = (uint8_t)(CHAR_0 + hundreds);
        if ((hundreds != 0u || tens != 0u) && i + 1u < OUT_MAX)
            out[i++] = (uint8_t)(CHAR_0 + tens);
        if (i + 1u < OUT_MAX)
            out[i++] = (uint8_t)(CHAR_0 + ones);
        emit_fg(out, &i, FG_BODY);
        emit_f7(out, &i, CHS_SHI_HI, CHS_SHI_LO);
    }
    finish(out, &i);
    print(out, left, top);
}

static const uint8_t k_trade_met[] = {
    0xF7, 0x00, 0x0D, 0x10, 0xF7, 0x00, 0x04, 0xC5,
    0xF7, 0x00, 0x08, 0x7F, 0xF7, 0x00, 0x07, 0x25,
    0xF7, 0x00, 0x07, 0x0D, 0xF7, 0x00, 0x05, 0x48,
    0xF7, 0x00, 0x0F, 0xA4, 0xF7, 0x00, 0x05, 0xE6,
    0xF7, 0x00, 0x08, 0x9E, 0xFF
};

static const uint8_t k_fateful[] = {
    0xF7, 0x00, 0x09, 0x94, 0xF7, 0x00, 0x10, 0xA1,
    0xF7, 0x00, 0x10, 0xD1, 0xF7, 0x00, 0x03, 0x4D,
    0xF7, 0x00, 0x03, 0x0B, 0xF7, 0x00, 0x0E, 0x0D,
    0xF7, 0x00, 0x0F, 0xA4, 0xFF
};

static void trim_gstring_var1(void)
{
    uint8_t *s = (uint8_t *)ADDR_GSTRING_VAR1;
    unsigned n = 0u;
    unsigned end;
    unsigned start = 0u;

    while (n < NAME_MAX && s[n] != 0xFFu)
        n++;
    while (start < n && (s[start] == 0x00u || s[start] == 0x7Fu))
        start++;
    end = n;
    /* GetMapName 常用 0x00 左右填固定宽；去掉后再拼「在…遇到。」 */
    while (end > start && (s[end - 1u] == 0x00u || s[end - 1u] == 0x7Fu))
        end--;
    if (start > 0u && start < end) {
        unsigned k;
        for (k = 0u; k < end - start; k++)
            s[k] = s[start + k];
        end -= start;
    } else if (start >= end) {
        end = 0u;
    }
    s[end] = 0xFF;
}

/* 行2：在{地点}相遇。 —— 整串一次 Menu_PrintText（FC01 切色），无空格；
 * 原地连续排版（12px 汉字 / 8px 拉丁），不再分段按 8px 图块取整留白。 */
static void print_met_line_loc(menu_print_t print, uint32_t left, uint32_t top,
                              uint32_t loc)
{
    uint8_t out[OUT_MAX];
    unsigned i = 0u;
    copy_loc_t copy_loc = (copy_loc_t)(ADDR_COPY_LOCATION | 1u);

    copy_loc((uint8_t *)ADDR_GSTRING_VAR1, loc);
    trim_gstring_var1();

    emit_fg(out, &i, FG_BODY);
    emit_f7(out, &i, CHS_ZAI_HI, CHS_ZAI_LO);
    emit_fg(out, &i, FG_HI);
    emit_pcs(out, &i, (const uint8_t *)ADDR_GSTRING_VAR1);
    emit_fg(out, &i, FG_BODY);
    emit_f7(out, &i, CHS_XIANG_HI, CHS_XIANG_LO);
    emit_f7(out, &i, CHS_YU_HI, CHS_YU_LO);
    if (i + 1u < OUT_MAX)
        out[i++] = CHAR_PERIOD;
    finish(out, &i);
    print(out, left, top);
}

void SummaryScreen_PrintTrainerMemo_hook_C(void *mon, uint32_t left,
                                           uint32_t top)
{
    menu_print_t print = (menu_print_t)(ADDR_MENU_PRINT_TEXT | 1u);
    fn1_t ot_match = (fn1_t)(ADDR_OT_MATCH_OWNER | 1u);
    fn2_t get_mon = (fn2_t)(ADDR_GET_MON_DATA | 1u);
    uint32_t line2_top;
    uint32_t match;
    uint32_t loc;
    uint32_t level;
    uint32_t met_game;

    left &= 0xFFu;
    top &= 0xFFu;
    line2_top = (top + 2u) & 0xFFu;

    match = ot_match(mon) & 0xFFu;
    if (match == 1u) {
        loc = get_mon(mon, MON_DATA_MET_LOCATION) & 0xFFu;
        level = get_mon(mon, MON_DATA_MET_LEVEL) & 0xFFu;
        if (loc > 0x57u) {
            print_nature_line(print, mon, left, top, 0, 0u);
            print(k_fateful, left, line2_top);
            return;
        }
        print_nature_line(print, mon, left, top, 1, level);
        print_met_line_loc(print, left, line2_top, loc);
        return;
    }

    met_game = get_mon(mon, MON_DATA_MET_GAME) & 0xFFu;
    loc = get_mon(mon, MON_DATA_MET_LOCATION) & 0xFFu;
    level = get_mon(mon, MON_DATA_MET_LEVEL) & 0xFFu;

    if (met_game == 0u || met_game > 3u) {
        print_nature_line(print, mon, left, top, 0, 0u);
        print(k_fateful, left, line2_top);
        return;
    }
    if (loc == 0xFFu) {
        print_nature_line(print, mon, left, top, 0, 0u);
        print(k_trade_met, left, line2_top);
        return;
    }
    if (loc == 0xFEu || loc > 0x57u) {
        print_nature_line(print, mon, left, top, 0, 0u);
        print(k_fateful, left, line2_top);
        return;
    }
    print_nature_line(print, mon, left, top, 1, level);
    print_met_line_loc(print, left, line2_top, loc);
}
