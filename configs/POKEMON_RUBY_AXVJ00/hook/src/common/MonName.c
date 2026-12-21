/* [doc-sync 2026-12-22] 由归档文档压缩的要点（改动代码逻辑时保持其成立）：
 * 文档64-宝可梦名字显示统一与坏蛋根因修复: // 昵称与原文种名一致才显示中文，否则显示自定义昵称；只读显示，严禁把中文名写回存档。
 * 文档64-宝可梦名字显示统一与坏蛋根因修复: // 中文物种名表在旁置区 0x089CA354（stride 24），原日文表 0x081CA354 不动；扩 stride 会写爆 GetSpeciesName 调用者缓冲导致坏蛋。
 */
/* MonName.c — 宝可梦名字「统一」取名逻辑（只读，绝不写回存档）
 *
 * 数据：
 *   日文原名表 0x081CA354（stride 6，count 412）—— 原版、不动。
 *   中文译名表 0x089CA354（stride 24，count 412，F7 00 hi lo … FF）
 *               = 日版地址 0x081CA354 + 8MB，落在 origin 8MB 之后的扩容空闲区。
 *
 * 语义（用户定）：昵称与原名对得上（未改名）→ 中文名；否则 → 昵称。
 *
 * 两个入口：
 *   MonName_ForDisplay(species, nickname)  —— 有 species id（从 mon 取），
 *       比较 nickname 与日文原名，相等返回中文表条目，否则返回 nickname。
 *   MonName_ReverseLookupJp(name)          —— 只有名字串（如队伍界面 nameBuffer），
 *       在日文表里反查；命中返回中文表条目，否则返回 0。
 *
 * 铁律：本文件只读，绝不调用任何 Set/写回；存档昵称永远保持日文。
 */
#include <stdint.h>
#include "game.h"

#define JP_TABLE  ADDR_SPECIES_NAMES_JP
#define CN_TABLE  ADDR_SPECIES_NAMES_CHS
#define NAME_COUNT 412u
#define JP_STRIDE  6u
#define CN_STRIDE  24u

/* 蛋 = charmap 0x02EE，串在 party hooks_origin.s 的 0x081B5100。
 * 中文「蛋」= F7 00 02 EE FF。反查时对 タマゴ(60 6f 8b ff) 特判返回它。 */
#define EGG_NAME_ADDR ADDR_EGG_NAME

/* 逐字节比较两串，直到 FF（含 FF 也算相等）。safe_n 上限防越界。 */
static int MonName_EqUntilFF(const uint8_t *a, const uint8_t *b)
{
    unsigned i = 0u;
    if (!a || !b)
        return 0;
    for (;;) {
        if (a[i] != b[i])
            return 0;
        if (a[i] == 0xFFu)
            return 1;
        ++i;
        if (i >= 32u)
            return 0;
    }
}

/* 蛋的昵称固定是 タマゴ(60 6F 8B FF)；蛋 species=0，原名表查不到，
 * 必须在 species 分支之前直接换成 party hooks_origin.s 的「蛋」串。
 * 只返回指针，不写回存档；调用方按 FF 拷贝，长度安全。 */
static int MonName_IsEggNick(const uint8_t *p)
{
    return p && p[0] == 0x60u && p[1] == 0x6Fu && p[2] == 0x8Bu && p[3] == 0xFFu;
}

/* 有 species id 时的显示名：未改名→中文，否则→昵称。返回指针。 */
const uint8_t *MonName_ForDisplay(uint16_t species, const uint8_t *nickname)
{
    if (MonName_IsEggNick(nickname))
        return (const uint8_t *)(uintptr_t)EGG_NAME_ADDR;
    if (species >= 1u && species < NAME_COUNT) {
        const uint8_t *jp = (const uint8_t *)(JP_TABLE + species * JP_STRIDE);
        if (nickname == 0)
            return (const uint8_t *)(CN_TABLE + species * CN_STRIDE);
        if (MonName_EqUntilFF(nickname, jp))
            return (const uint8_t *)(CN_TABLE + species * CN_STRIDE);
    }
    return nickname;
}

/* 只有名字串时的反查：命中日文原名→返回中文表条目；否则 0。 */
uint32_t MonName_ReverseLookupJp(const uint8_t *p)
{
    unsigned sp, i;

    if (!p)
        return 0u;
    if (p[0] == 0xFFu || p[0] >= 0xF0u)   /* 空串 / 控制码 / 已是中文 */
        return 0u;

    /* 蛋（タマゴ）特判 */
    if (p[0] == 0x60u && p[1] == 0x6Fu && p[2] == 0x8Bu && p[3] == 0xFFu)
        return EGG_NAME_ADDR;

    for (sp = 1u; sp < NAME_COUNT; ++sp) {
        const uint8_t *cand = (const uint8_t *)(JP_TABLE + sp * JP_STRIDE);
        for (i = 0u; i < JP_STRIDE; ++i) {
            if (cand[i] != p[i])
                break;
            if (cand[i] == 0xFFu)
                return CN_TABLE + sp * CN_STRIDE;
        }
    }
    return 0u;
}

/* 前缀反查：呼叫方给的缓冲不是纯昵称，而是「昵称 + 性别/‘/Lv’/数字」。
 * 例如 Trade Center 队伍列表的 0x08047684 会把后缀追加进同一缓冲，
 * 精确反查（要求候选名在 p 同位置以 FF 结束）必然失配。
 *
 * 规则：候选日文名是 p 的前缀即命中；多组命中时取最长，避免
 * 「短名恰好是长名前缀」时换成错误条目（日文表有 11 组这种对）。
 * 表基址由调用方传入，纯函数，可在宿主上做单元测试。
 * 返回中文表条目地址；未命中返回 0。只读，不写存档。
 */
const uint8_t *MonName_ReverseLookupJpPrefix(const uint8_t *p,
                                             const uint8_t *jp_table,
                                             const uint8_t *cn_table,
                                             unsigned count,
                                             unsigned jp_stride,
                                             unsigned cn_stride,
                                             const uint8_t *egg_name)
{
    unsigned sp, i;
    unsigned best_len = 0u;
    const uint8_t *best = 0;

    if (!p || !jp_table || !cn_table || !jp_stride || !cn_stride)
        return 0;
    if (p[0] == 0xFFu || p[0] >= 0xF0u)   /* 空串 / 控制码 / 已是中文 */
        return 0;

    /* 蛋名固定 タマゴ(60 6F 8B)，后面可能紧跟 /Lv 后缀。 */
    if (egg_name && p[0] == 0x60u && p[1] == 0x6Fu && p[2] == 0x8Bu &&
        (p[3] == 0xFFu || p[3] == 0xBAu))
        return egg_name;

    for (sp = 1u; sp < count; ++sp) {
        const uint8_t *cand = jp_table + sp * jp_stride;
        for (i = 0u; i < jp_stride; ++i) {
            if (cand[i] == 0xFFu) {
                if (i > best_len) {
                    best_len = i;
                    best = cn_table + sp * cn_stride;
                }
                break;
            }
            if (cand[i] != p[i])
                break;
        }
    }
    return best;
}

/* ─────────────────────────────────────────────────────────────────────
 * GetMonNickname 入口重写（0x0806B364）
 *   原函数：GetMonData(mon, NICKNAME, dst); StringGetEnd10(dst)
 *          —— StringGetEnd10 会把名字截到 10 字节，中文 3~4 字放不下。
 *   这里完全重实现：取 species + nickname → MonName_ForDisplay → 整名+FF
 *   写进 dst（调用者缓冲，实测 0x020231F0 / gStringVar1，均大缓冲）。
 *   只读，绝不写回 mon/存档。
 * ───────────────────────────────────────────────────────────────────── */
typedef uint32_t (*MonName_GetMonDataFn)(void *mon, int32_t field, void *data);
#define MONNAME_GETMONDATA ((MonName_GetMonDataFn)(ADDR_GET_MON_DATA | 1u))  /* Thumb |1 */

void GetMonNickname_Hook(uint32_t mon, uint8_t *dst)
{
    uint8_t nick[16];
    uint16_t species = 0u;
    const uint8_t *disp;
    unsigned i;

    if (!dst)
        return;
    MONNAME_GETMONDATA((void *)mon, 2, nick);            /* NICKNAME→nick */
    species = (uint16_t)MONNAME_GETMONDATA((void *)mon, 11, &species);
    /* ↑ SPECIES 是 GetMonData 的**返回值 r0**，不写入缓冲。 */
    disp = MonName_ForDisplay(species, nick);
    if (!disp)
        disp = nick;
    for (i = 0u; i < 48u; ++i) {
        dst[i] = disp[i];
        if (disp[i] == 0xFFu)
            break;
    }
}

/* 血条名字 hook A（0x08042440）用：把显示名写进 dst(gDSB+3 大缓冲)，
 * rename-aware（改名的怪保持昵称），返回 EOS(FF) 地址。只读。 */
uint8_t *MonName_HealthboxCopy(uint8_t *dst, uint32_t mon)
{
    uint8_t nick[16];
    uint16_t species = 0u;
    const uint8_t *disp;
    unsigned i;

    if (!dst)
        return dst;
    MONNAME_GETMONDATA((void *)mon, 2, nick);            /* NICKNAME→nick */
    species = (uint16_t)MONNAME_GETMONDATA((void *)mon, 11, &species);
    /* ↑ SPECIES 为 GetMonData 返回值 r0，不写缓冲。 */
    disp = MonName_ForDisplay(species, nick);
    if (!disp)
        disp = nick;
    /* 血条名字区只有 6 个 64B 单元；原版给性别符号留最后一格，
     * 名字最多 5 个字形。这里必须按字形截断：6 个拉丁字（ODDISH）
     * 全写进去会把性别挤到第 7 格，实机就是名字框左侧旧性别 +
     * 上方横线（BUG-39）。F7 汉字按 4B 一个字形计。 */
    i = 0u;
    {
        unsigned glyphs = 0u;

        while (i < 40u && glyphs < 5u) {
            uint8_t c = disp[i];

            if (c == 0xFFu)
                break;
            if (c == 0xF7u && i + 1u < 40u && disp[i + 1u] == 0u) {
                if (i + 3u >= 40u)
                    break;
                dst[i] = disp[i];
                dst[i + 1u] = disp[i + 1u];
                dst[i + 2u] = disp[i + 2u];
                dst[i + 3u] = disp[i + 3u];
                i += 4u;
            } else {
                dst[i] = c;
                i += 1u;
            }
            ++glyphs;
        }
    }
    dst[i] = 0xFFu;
    return dst + i;
}


/* ─────────────────────────────────────────────────────────────────────
 * 殿堂（Hall of Fame）个体信息行的「/宝可梦名」段。
 *
 * 入口：JP 0x0813DEDE 处 `bl Menu_PrintText`（HallOfFame_PrintMonInfo 内
 *       第三段打印，r0 指向栈上串：0xBA('/') + 日文物种名 + 性别/空格 + FF）。
 *       JP 函数用 gSpeciesNames 日文表（stride 6）直接拼串，中文产物下仍显示
 *       日文假名；改为用同一物种索引取中文表（0x089CA354, stride 24）的
 *       F7 字串，保留原斜杠、性别字节与位置参数。无匹配时回退原串。
 * ───────────────────────────────────────────────────────────────────── */
typedef void (*MenuPrintTextFn)(const uint8_t *str, uint32_t x, uint32_t y);
#define MENU_PRINT_TEXT_ADDR (ADDR_MENU_PRINT_TEXT | 1u)

/* HallOfFame 名字行协作状态（单字节，0x0203FD31；实证恒零区
 * 0x0203FC00..0x0203FDFF 内 FD31..FD3F 未被其它 hook 占用）：
 *   0x00         = 昵称是自定义名（原样打印），物种 hook 照旧打印 "/中文物种名+性别"；
 *   0x80 | col   = 昵称已等同默认物种名并按中文打印；物种 hook 只在 col 列
 *                  补打性别/空格尾字节（不再重复 "/中文物种名"，避免 5 字名
 *                  超出 HOF 文本窗右边界并覆盖昵称）。 */
#define HOF_LAYOUT_SCRATCH 0x0203FD31u

void HallOfFame_SpeciesLine_C(const uint8_t *src, uint32_t x, uint32_t y)
{
    uint8_t out[64];
    const uint8_t *cn = 0;
    const uint8_t *t;
    const uint8_t *jp;
    unsigned sp, i, k, jlen = 0u;

    if (!src)
        return;
    if (src[0] != 0xBAu) {                 /* 仅处理 '/' 开头的物种名段 */
        ((MenuPrintTextFn)MENU_PRINT_TEXT_ADDR)(src, x, y);
        return;
    }
    jp = src + 1u;
    for (sp = 1u; sp < NAME_COUNT; ++sp) {
        const uint8_t *cand = (const uint8_t *)(uintptr_t)(JP_TABLE + sp * JP_STRIDE);
        for (i = 0u; i < JP_STRIDE; ++i) {
            if (cand[i] == 0xFFu)
                break;
            if (cand[i] != jp[i])
                break;
        }
        if (cand[i] == 0xFFu && i > 0u) {
            uint8_t tail = jp[i];
            if (tail == 0x00u || tail == 0xB5u || tail == 0xB6u || tail == 0xFFu) {
                cn = (const uint8_t *)(uintptr_t)(CN_TABLE + sp * CN_STRIDE);
                jlen = i;
                break;
            }
        }
    }
    if (!cn) {
        ((MenuPrintTextFn)MENU_PRINT_TEXT_ADDR)(src, x, y);
        return;
    }

    k = 0u;
    out[k++] = src[0];                     /* 原斜杠 '/' */
    for (i = 0u; i < CN_STRIDE && cn[i] != 0xFFu && k < 52u; ++i)
        out[k++] = cn[i];
    t = jp + jlen;
    for (i = 0u; i < 4u && t[i] != 0xFFu && k < 62u; ++i)
        out[k++] = t[i];                   /* 性别/空格尾部 */
    out[k] = 0xFFu;
    {
        unsigned raw = (unsigned)(*(volatile const uint8_t *)(uintptr_t)HOF_LAYOUT_SCRATCH);
        *(volatile uint8_t *)(uintptr_t)HOF_LAYOUT_SCRATCH = 0u;
        if (raw & 0x80u) {
            /* 昵称已按默认物种中文名显示；只在昵称后补性别/空格尾字节 */
            uint8_t tailout[8];
            unsigned tk = 0u;
            t = jp + jlen;
            for (i = 0u; i < 4u && t[i] != 0xFFu; ++i)
                tailout[tk++] = t[i];
            tailout[tk] = 0xFFu;
            if (tk > 0u)
                ((MenuPrintTextFn)MENU_PRINT_TEXT_ADDR)(tailout, raw & 0x7Fu, y);
            return;
        }
        ((MenuPrintTextFn)MENU_PRINT_TEXT_ADDR)(out, x, y);
    }
}

/* ─────────────────────────────────────────────────────────────────────
 * 殿堂（Hall of Fame）昵称段。
 *
 * 入口：JP 0x0813DDDC 处 `bl Menu_PrintText`（HallOfFame_PrintMonInfo 内
 *       第二段打印，r0 指向栈上昵称串，最多 5 字节 + FF）。
 *       主存档（默认日文昵称，如 キノココ / タマゴ）在中文引擎里显示日文；
 *       按统一取名规则：昵称与原物种日文名（含截断前缀）/蛋名一致 → 用中文表
 *       的名字；自定义昵称（如 ODDISH）反查不中 → 原样打印。
 * ───────────────────────────────────────────────────────────────────── */
void HallOfFame_NickLine_C(const uint8_t *src, uint32_t x, uint32_t y)
{
    uint8_t out[48];
    const uint8_t *cn;
    unsigned i, k;

    if (!src)
        return;
    *(volatile uint8_t *)(uintptr_t)HOF_LAYOUT_SCRATCH = 0u;
    cn = MonName_ReverseLookupJpPrefix(
        src,
        (const uint8_t *)(uintptr_t)JP_TABLE,
        (const uint8_t *)(uintptr_t)CN_TABLE,
        NAME_COUNT, JP_STRIDE, CN_STRIDE,
        (const uint8_t *)(uintptr_t)EGG_NAME_ADDR);
    if (!cn) {
        ((MenuPrintTextFn)MENU_PRINT_TEXT_ADDR)(src, x, y);
        return;
    }
    {
        unsigned width = 0u;
        k = 0u;
        i = 0u;
        while (i < CN_STRIDE && cn[i] != 0xFFu && k < 44u) {
            if (cn[i] == 0xF7u && i + 3u < CN_STRIDE && cn[i + 1u] == 0u) {
                out[k++] = cn[i++];
                out[k++] = cn[i++];
                out[k++] = cn[i++];
                out[k++] = cn[i++];
                width += 12u;
            } else {
                out[k++] = cn[i++];
                width += 8u;
            }
        }
        out[k] = 0xFFu;
        {
            unsigned col = (x & 0xFFu) + (width + 7u) / 8u;
            *(volatile uint8_t *)(uintptr_t)HOF_LAYOUT_SCRATCH =
                (uint8_t)(0x80u | (col & 0x7Fu));
        }
    }
    ((MenuPrintTextFn)MENU_PRINT_TEXT_ADDR)(out, x, y);
}
