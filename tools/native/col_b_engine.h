/* ---- Colombia's Categoría B (Torneo BetPlay) on the knockout maker (FL27) ----
 *
 * MODELO REAL:
 *   1) Fase regular: 1 SOLA RUEDA (single round-robin, 16 equipos, 15 fechas)
 *   2) Cuadrangulares semifinales: IDA Y VUELTA (2 grupos de 4, 6 fechas por grupo)
 *   3) Final de semestre: ida y vuelta (a cargo del certamen)
 *   4) Ascensos: 4 escenarios Dimayor según reclasificación anual
 *
 * World file:
 *   xline fl26_col_b_sem <ape_base> <ape_quad> <ape_fin> <cla_base> <cla_quad> <cla_fin> <fill_ape> <fill_cla> <reserved>
 *   xline fl26_col_b_sem_promoted <reg>
 *
 * Regs internos (no configurar):
 *   CP_COL_B_BASE + 10 = Gran Final Anual
 *   CP_COL_B_BASE + 11 = Repechaje
 */

#ifndef CP_COL_B_BASE
#define CP_COL_B_BASE 270
#endif

#define COL_B_GF_REG  (CP_COL_B_BASE + 10)   /* Gran Final Anual */
#define COL_B_REP_REG (CP_COL_B_BASE + 11)   /* Repechaje */

typedef struct { uint32_t club; int pts, w, gd, gf, ga, pos; } colb_row_t;

typedef struct {
    int on;
    uint16_t ape_base, ape_quad, ape_fin;
    uint16_t cla_base, cla_quad, cla_fin;
    uint16_t fill_ape, fill_cla;
    int ape_made, cla_made;
    int gf_made, rep_made;
} col_b_sem_t;
static col_b_sem_t g_cbs;

/* ---------- Helpers ---------- */

static void* colb_blk(void) { return orc_blk(); }

static unsigned char* colb_matches(uint32_t* cap)
{
    const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
    const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
    if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0x88 || cs[0] != 0x81 || cs[1] != 0xff) return 0;
    uint32_t base = *(const uint32_t*)(bs + 3);
    *cap = *(const uint32_t*)(cs + 2);
    unsigned char* blk = (unsigned char*)colb_blk();
    if (!blk || !*cap || *cap > 200000) return 0;
    return blk + base;
}

/* Acumula (add=1) o reinicia (add=0) contadores. normal_only: solo 90'. */
static void colb_count(colb_row_t* rows, int n, uint16_t reg, int year, int normal_only, int add)
{
    if (!add) for (int i = 0; i < n; i++)
        rows[i].pts = rows[i].w = rows[i].gd = rows[i].gf = rows[i].ga = 0;
    uint32_t cap = 0; unsigned char* mt = colb_matches(&cap);
    if (!mt) return;
    for (uint32_t i = 0; i < cap; i++) {
        const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
        if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) || *(const uint16_t*)(m + 8) != year) continue;
        if (*(const uint16_t*)(m + 4) != reg) continue;
        uint32_t side[2] = { *(const uint32_t*)(m + 0x14), *(const uint32_t*)(m + 0x18) };
        int g[2] = { m[0x1c] + (normal_only ? 0 : m[0x1d]), m[0x1f] + (normal_only ? 0 : m[0x20]) };
        for (int j = 0; j < 2; j++)
            for (int k = 0; k < n; k++) {
                if (!rows[k].club) continue;
                if (same_club(rows[k].club, side[j])) {
                    int me = g[j], them = g[1 - j];
                    rows[k].pts += me > them ? 3 : me == them ? 1 : 0;
                    rows[k].w   += me > them;
                    rows[k].gd  += me - them;
                    rows[k].gf  += me;
                    rows[k].ga  += them;
                }
            }
    }
}

static int colb_better(const colb_row_t* a, const colb_row_t* b)
{
    if (a->pts != b->pts) return a->pts > b->pts;
    if (a->w   != b->w)   return a->w   > b->w;
    if (a->gd  != b->gd)  return a->gd  > b->gd;
    if (a->ga == 0 && b->ga > 0 && a->gf > 0) return 1;
    if (b->ga == 0 && a->ga > 0 && b->gf > 0) return 0;
    if (a->ga > 0 && b->ga > 0) {
        long long lhs = (long long)a->gf * b->ga;
        long long rhs = (long long)b->gf * a->ga;
        if (lhs != rhs) return lhs > rhs;
    }
    if (a->gf != b->gf) return a->gf > b->gf;
    if (a->ga != b->ga) return a->ga < b->ga;
    return a->pos < b->pos;
}

static void colb_sort(colb_row_t* r, int n)
{
    for (int a = 1; a < n; a++)
        for (int b = a; b > 0 && colb_better(&r[b], &r[b-1]); b--) {
            colb_row_t t = r[b]; r[b] = r[b-1]; r[b-1] = t;
        }
}

static int colb_league_over(uint16_t reg)
{
    int m = ccup_matches(reg), u = ccup_unplayed(reg);
    return m > 0 && u == 0;
}

static void colb_set_list(uint16_t reg, const uint32_t* cl, unsigned n)
{
    uint32_t lst[16]; unsigned k = n > 16 ? 16 : n;
    memcpy(lst, cl, sizeof(uint32_t) * k);
    u32vec va = { lst, lst + k, lst + k };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(reg, &va, 1);
    run_flush();
}

/* ---------- Cuadrangulares (ida y vuelta) ---------- */

static int colb_make_quads(uint16_t base_reg, uint16_t quad_reg, int year, const char* tag)
{
    unsigned char* first = ko_round(quad_reg, 0x21);
    if (!orc_fresh(quad_reg, first, year)) return 2;   /* ya hechos este año */

    uint32_t q[2][4]; const char* how = ""; int ok = 1;
    static const int P[2][4] = { { 1, 4, 5, 8 }, { 2, 3, 6, 7 } };
    for (int g = 0; g < 2; g++)
        for (int i = 0; i < 4; i++) {
            uint32_t c = cwc_club(base_reg, P[g][i], &how);
            ok &= (c != 0);
            q[g][i] = c ? canon_club(c) : 0;
        }
    if (!ok) return 0;

    static const uint8_t QK_IDA[3]    = { 0x21, 0x22, 0x23 };
    static const uint8_t QK_VUELTA[3] = { 0x24, 0x25, 0x26 };
    kc_create_fn mk = (kc_create_fn)(uintptr_t)(g_base + CREATE_RVA);
    orc_register(quad_reg, year, tag);

    static const int IDA[3][2][2] = {
        { { 0, 1 }, { 2, 3 } },
        { { 0, 2 }, { 1, 3 } },
        { { 0, 3 }, { 1, 2 } }
    };
    static const int VUELTA[3][2][2] = {
        { { 1, 0 }, { 3, 2 } },
        { { 2, 0 }, { 3, 1 } },
        { { 3, 0 }, { 2, 1 } }
    };

    for (int k = 0; k < 3; k++) {
        uint32_t cl[8]; unsigned n = 0;
        for (int g = 0; g < 2; g++)
            for (int pr = 0; pr < 2; pr++) {
                cl[n++] = q[g][IDA[k][pr][0]];
                cl[n++] = q[g][IDA[k][pr][1]];
            }
        struct { uint32_t* b; uint32_t* e; uint32_t* c; } v1 = { cl, cl+8, cl+8 };
        for (unsigned t = 0; t < 4; t++) mk(0, &v1, quad_reg, QK_IDA[k], 0, t);

        n = 0;
        for (int g = 0; g < 2; g++)
            for (int pr = 0; pr < 2; pr++) {
                cl[n++] = q[g][VUELTA[k][pr][0]];
                cl[n++] = q[g][VUELTA[k][pr][1]];
            }
        struct { uint32_t* b; uint32_t* e; uint32_t* c; } v2 = { cl, cl+8, cl+8 };
        for (unsigned t = 0; t < 4; t++) mk(0, &v2, quad_reg, QK_VUELTA[k], 1, t);
    }

    uint32_t all[8];
    for (int i = 0; i < 8; i++) all[i] = q[i/4][i%4];
    colb_set_list(quad_reg, all, 8);
    return 1;
}

/* ---------- Series de desempate (Gran Final / Repechaje) ---------- */

static int colb_make_serie(uint16_t reg, uint32_t club_a, uint32_t club_b, int year, const char* tag)
{
    unsigned char* rnd = ko_round(reg, 0x01);
    if (!orc_fresh(reg, rnd, year)) return 2;   /* ya hecha */

    kc_create_fn mk = (kc_create_fn)(uintptr_t)(g_base + CREATE_RVA);
    orc_register(reg, year, tag);

    uint32_t ida[2] = { club_a, club_b };
    struct { uint32_t* b; uint32_t* e; uint32_t* c; } v1 = { ida, ida+2, ida+2 };
    mk(0, &v1, reg, 0x01, 0, 0);

    uint32_t vuelta[2] = { club_b, club_a };
    struct { uint32_t* b; uint32_t* e; uint32_t* c; } v2 = { vuelta, vuelta+2, vuelta+2 };
    mk(0, &v2, reg, 0x01, 1, 0);
    return 1;
}

static uint32_t colb_serie_winner(uint16_t reg, int year)
{
    unsigned char* rnd = ko_round(reg, 0x01);
    int y = year;
    if (orc_fresh(reg, rnd, y)) y = year - 1;   /* puede extenderse a enero del año siguiente */
    if (orc_fresh(reg, rnd, y)) return 0;        /* no existe */
    if (ko_slots(rnd) < 1) return 0;
    uint32_t* sl = ko_slot(rnd, 0);
    const uint16_t* ids = (const uint16_t*)(sl + 2);
    unsigned char* m1 = ko_match(ids[0], reg);
    unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_match(ids[1], reg);
    if (!m1 || !(m1[7] & 0x40) || !m2 || !(m2[7] & 0x40)) return 0;
    uint32_t w = orc_tie_winner(sl, reg);
    return (w >> 14) ? canon_club(w) : 0;
}

/* ---------- Reclasificación anual y campeones ---------- */

static void colb_reclasif(colb_row_t* rows, int year)
{
    const char* how = "";
    for (int i = 0; i < 16; i++) {
        uint32_t c = cwc_club(g_cbs.ape_base, i + 1, &how);
        rows[i].club = c ? canon_club(c) : 0;
        rows[i].pos  = i;
    }
    colb_count(rows, 16, g_cbs.ape_base, year, 1, 0);
    colb_count(rows, 16, g_cbs.ape_quad, year, 1, 1);
    colb_count(rows, 16, g_cbs.cla_base, year, 1, 1);
    colb_count(rows, 16, g_cbs.cla_quad, year, 1, 1);
    colb_sort(rows, 16);
}

static int colb_get_champions(uint32_t* ape, uint32_t* cla)
{
    const char* how = "";
    *ape = *cla = 0;
    uint32_t c1 = cwc_club(g_cbs.ape_fin, 1, &how);
    uint32_t c2 = cwc_club(g_cbs.cla_fin, 1, &how);
    if (c1) *ape = canon_club(c1);
    if (c2) *cla = canon_club(c2);
    return (*ape != 0) && (*cla != 0);
}

/* ---------- Exportes públicos ---------- */

__declspec(dllexport) int fl26_col_b_sem(const uint32_t* v, int n)
{
    g_cbs.on = 0;
    if (!v || n != 9) { logf("fl26swiss: col_b_sem -- bad line (%d values)", n); return 0; }
    g_cbs.ape_base = (uint16_t)v[0];
    g_cbs.ape_quad = (uint16_t)v[1];
    g_cbs.ape_fin  = (uint16_t)v[2];
    g_cbs.cla_base = (uint16_t)v[3];
    g_cbs.cla_quad = (uint16_t)v[4];
    g_cbs.cla_fin  = (uint16_t)v[5];
    g_cbs.fill_ape = (uint16_t)v[6];
    g_cbs.fill_cla = (uint16_t)v[7];
    g_cbs.ape_made = g_cbs.cla_made = -1000;
    g_cbs.gf_made  = g_cbs.rep_made = -1000;
    g_cbs.on = 1;
    logf("fl26swiss: col_b_sem -- Categoria B init: ape %u/%u/%u cla %u/%u/%u, fill %u/%u",
         (unsigned)g_cbs.ape_base, (unsigned)g_cbs.ape_quad, (unsigned)g_cbs.ape_fin,
         (unsigned)g_cbs.cla_base, (unsigned)g_cbs.cla_quad, (unsigned)g_cbs.cla_fin,
         (unsigned)g_cbs.fill_ape, (unsigned)g_cbs.fill_cla);
    return 1;
}

__declspec(dllexport) int fl26_col_b_sem_promoted(uint32_t reg, uint32_t* out, int cap)
{
    int year = orc_cal_year();
    if (!out || cap < 2 || year < 0 || !g_cbs.on) return 0;

    /* Solo responder si reg es nuestra */
    int mine = (reg == CP_COL_B_BASE || reg == g_cbs.ape_base || reg == g_cbs.ape_quad ||
                reg == g_cbs.ape_fin   || reg == g_cbs.cla_base || reg == g_cbs.cla_quad ||
                reg == g_cbs.cla_fin   || reg == COL_B_GF_REG   || reg == COL_B_REP_REG);
    if (!mine) return 0;

    uint32_t ape_champ, cla_champ;
    if (!colb_get_champions(&ape_champ, &cla_champ)) return 0;

    colb_row_t rows[16];
    colb_reclasif(rows, year);
    int pos_ape = 99, pos_cla = 99;
    for (int i = 0; i < 16; i++) {
        if (rows[i].club && same_club(rows[i].club, ape_champ)) pos_ape = i + 1;
        if (rows[i].club && same_club(rows[i].club, cla_champ)) pos_cla = i + 1;
    }

    /* Escenario 1: mismo campeón */
    if (same_club(ape_champ, cla_champ)) {
        out[0] = ape_champ;
        uint32_t rw = colb_serie_winner(COL_B_REP_REG, year);
        if (rw) { out[1] = rw; logf("fl26swiss: col_b -- ascenso #1 %08x (mismo campeon), #2 %08x (repechaje)", ape_champ, rw); return 2; }
        logf("fl26swiss: col_b -- ascenso #1 %08x (mismo campeon); repechaje pendiente", ape_champ);
        return 1;
    }

    /* Escenario 2: ambos en top 2 */
    if (pos_ape <= 2 && pos_cla <= 2) {
        out[0] = ape_champ; out[1] = cla_champ;
        logf("fl26swiss: col_b -- ascensos directos #1 %08x #2 %08x (ambos en top 2)", ape_champ, cla_champ);
        return 2;
    }

    /* Escenario 3: uno en top 2 */
    if (pos_ape <= 2 || pos_cla <= 2) {
        uint32_t direct = (pos_ape <= 2) ? ape_champ : cla_champ;
        out[0] = direct;
        uint32_t rw = colb_serie_winner(COL_B_REP_REG, year);
        if (rw) { out[1] = rw; logf("fl26swiss: col_b -- ascenso #1 %08x (top 2), #2 %08x (repechaje)", direct, rw); return 2; }
        logf("fl26swiss: col_b -- ascenso #1 %08x (top 2); repechaje pendiente", direct);
        return 1;
    }

    /* Escenario 4: ninguno en top 2 */
    uint32_t gw = colb_serie_winner(COL_B_GF_REG, year);
    if (!gw) { logf("fl26swiss: col_b -- Gran Final pendiente (ningun campeon en top 2)"); return 0; }
    out[0] = gw;
    uint32_t rw = colb_serie_winner(COL_B_REP_REG, year);
    if (rw) { out[1] = rw; logf("fl26swiss: col_b -- ascenso #1 %08x (Gran Final), #2 %08x (repechaje)", gw, rw); return 2; }
    logf("fl26swiss: col_b -- ascenso #1 %08x (Gran Final); repechaje pendiente", gw);
    return 1;
}

/* ---------- Tick diario ---------- */

static void col_b_sem_tick(void)
{
    if (!g_cbs.on || !g_base) return;
    int d = today(), year = orc_cal_year();
    if (d < 1 || year < 0) return;
    static int tried = -100000;
    if (tried == abs_day()) return;
    tried = abs_day();

    /* 1) Cuadrangulares Apertura */
    if (g_cbs.ape_made != year && d >= g_cbs.fill_ape && colb_league_over(g_cbs.ape_base)) {
        int r = colb_make_quads(g_cbs.ape_base, g_cbs.ape_quad, year, "col_b ape quad");
        g_cbs.ape_made = year;
        if (r == 1) { logf("fl26swiss: col_b -- day %d: cuadrangulares Apertura hechos", d); sched_rebuild("col_b ape quad made"); }
    }

    /* 2) Cuadrangulares Clausura */
    if (g_cbs.cla_made != year && d >= g_cbs.fill_cla && colb_league_over(g_cbs.cla_base)) {
        int r = colb_make_quads(g_cbs.cla_base, g_cbs.cla_quad, year, "col_b cla quad");
        g_cbs.cla_made = year;
        if (r == 1) { logf("fl26swiss: col_b -- day %d: cuadrangulares Clausura hechos", d); sched_rebuild("col_b cla quad made"); }
    }

    /* 3) Series de ascenso (sólo cuando ambos finales terminaron) */
    uint32_t ape_champ, cla_champ;
    if (!colb_get_champions(&ape_champ, &cla_champ)) return;

    colb_row_t rows[16];
    colb_reclasif(rows, year);
    int pos_ape = 99, pos_cla = 99;
    for (int i = 0; i < 16; i++) {
        if (rows[i].club && same_club(rows[i].club, ape_champ)) pos_ape = i + 1;
        if (rows[i].club && same_club(rows[i].club, cla_champ)) pos_cla = i + 1;
    }

    uint32_t rep_a = 0, rep_b = 0;
    int need_rep = 0, need_gf = 0;

    if (same_club(ape_champ, cla_champ)) {
        need_rep = 1;
        int found = 0;
        for (int i = 0; i < 16 && found < 2; i++)
            if (rows[i].club && !same_club(rows[i].club, ape_champ)) {
                if (found == 0) rep_a = rows[i].club; else rep_b = rows[i].club;
                found++;
            }
    } else if (pos_ape <= 2 && pos_cla <= 2) {
        /* nada */
    } else if (pos_ape <= 2 || pos_cla <= 2) {
        need_rep = 1;
        uint32_t direct = (pos_ape <= 2) ? ape_champ : cla_champ;
        uint32_t other  = (pos_ape <= 2) ? cla_champ : ape_champ;
        rep_a = other;
        for (int i = 0; i < 16; i++)
            if (rows[i].club && !same_club(rows[i].club, direct) && !same_club(rows[i].club, other)) {
                rep_b = rows[i].club; break;
            }
    } else {
        need_gf = 1;
        if (g_cbs.gf_made != year) {
            int r = colb_make_serie(COL_B_GF_REG, ape_champ, cla_champ, year, "col_b gran final");
            g_cbs.gf_made = year;
            if (r == 1) logf("fl26swiss: col_b -- day %d: Gran Final Anual hecha: %08x v %08x", d, ape_champ, cla_champ);
        }
        uint32_t gw = colb_serie_winner(COL_B_GF_REG, year);
        if (gw) {
            need_rep = 1;
            rep_a = same_club(gw, ape_champ) ? cla_champ : ape_champ;
            for (int i = 0; i < 16; i++)
                if (rows[i].club && !same_club(rows[i].club, ape_champ) && !same_club(rows[i].club, cla_champ)) {
                    rep_b = rows[i].club; break;
                }
        }
    }

    if (need_rep && rep_a && rep_b && g_cbs.rep_made != year) {
        int r = colb_make_serie(COL_B_REP_REG, rep_a, rep_b, year, "col_b repechaje");
        g_cbs.rep_made = year;
        if (r == 1) logf("fl26swiss: col_b -- day %d: Repechaje hecho: %08x v %08x", d, rep_a, rep_b);
    }
}

/* Tick unificado que llama el main de fl26swiss.c */
static void col_b_tick(void)
{
    col_b_sem_tick();
}