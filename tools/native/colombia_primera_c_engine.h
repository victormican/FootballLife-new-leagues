/* ---- Colombia's Primera C (Difutbol 2026 & 2027 C1/C2 split) on the knockout maker (FL27) ----
 *
 * Adapted from brasil_engine.h for the Colombian Primera C format (Wikipedia 2026):
 *   - 2026 Open Regional Format: 27 regional groups divided into 3 zones:
 *       * Zona Centro (Groups 1..16)
 *       * Zona Caribe (Groups 17..24)
 *       * Zona Santanderes (Groups 25..27)
 *     Qualification from groups depends on group size (4-6 -> top 2; 7-8 -> top 3; 9-10 -> top 4; 11-12 -> top 5)
 *     plus "Mejores Perdedores" (lucky losers) to balance brackets.
 *   - Knockout Stage (Fase Eliminatoria - 7 two-legged rounds):
 *       0 Segunda fase (kinds 0x20, 0x21)
 *       1 Tercera fase (0x30)
 *       2 Cuarta fase (0x2e)
 *       3 Quinta fase (0x33)
 *       4 Sexta fase + Mejor perdedor (0x31)
 *       5 Semifinales (0x34)
 *       6 Gran Final (0x35)
 *   - 2027+ Restructuring (Primera C1 & Primera C2):
 *       * Top 30 clubs from the 2026 overall campaign qualify for the new "Primera C1" (3rd tier, 30 clubs)
 *         from 2027 onwards, while remaining clubs stay in "Primera C2" (4th tier, regional groups) with
 *         15 promotions / 15 relegations per year (supported via fl26_col_rshape & fl26_col_promoted).
 *
 * World file (`xline <export> <numbers>`, fl26swiss.lua hands the numbers as uint32):
 *   xline fl26_col_pcko <R> <ng> <group regs x ng> <fill x7> <days x14>
 *     Primera C knockout on ONE regulation R (up to 27 groups, 7 two-legged rounds).
 *     Better overall campaign (points, wins, goal diff, goals) plays leg 2 at home.
 *     Top 30 clubs in final 2026 classification advance to Primera C1 2027 (fl26_col_promoted).
 *   xline fl26_col_cquad <R> <F> <ns> <source league regs x ns> <fill> <days x6> <final d1> <final d2>
 *     Optional Quadrangular phase (for Primera C1 2027+ or Zona finals): two groups of four (1-4-5-8 & 2-3-6-7),
 *     home and away, followed by a two-legged Grand Final (0x35).
 *   xline fl26_col_cqleague <A> <B>
 *     Quadrangulars as two real leagues of four (A, B: asleep until first phase ends via fl26join rlate).
 *   xline fl26_col_rshape <reg> <first year> <clubs> <legs> ...
 *     League shape transition from a season on (e.g. Primera C1: 30 clubs from 2027).
 */
#include "col_octavos_rule.h"

#define COL_ROUNDS 7
#ifndef CP_COL_BASE
#define CP_COL_BASE 250
#endif
static const uint8_t COL_KIND[COL_ROUNDS][2] = {
  { 0x20, 0x21 }, /* Segunda fase (zonal) */
  { 0x30, 0 },    /* Tercera fase */
  { 0x2e, 0 },    /* Cuarta fase */
  { 0x33, 0 },    /* Quinta fase */
  { 0x31, 0 },    /* Sexta fase */
  { 0x34, 0 },    /* Semifinales */
  { 0x35, 0 }     /* Gran Final */
};
static const char* const COL_NAME[COL_ROUNDS] = {
  "segunda fase", "tercera fase", "cuarta fase", "quinta fase",
  "sexta fase", "semifinales", "final"
};

#define COL_MAXG 32  /* Supports all 27 Difutbol 2026 regional groups (16 Centro + 8 Caribe + 3 Santanderes) */
typedef struct {
  int on;
  uint16_t reg;
  int ng;
  uint16_t g[COL_MAXG];
  uint16_t fill[COL_ROUNDS], day[COL_ROUNDS][2];
  int made[COL_ROUNDS], champ_year;
} pcko_t;
static pcko_t g_pc;

#define PCQ_MAXS 4
static const uint8_t PCQ_KIND[3] = { 0x21, 0x22, 0x23 };
typedef struct {
  int on;
  uint16_t reg, freg;
  int ns;
  uint16_t src[PCQ_MAXS];
  uint16_t fill, day[6], fday[2];
  int made, fmade;
} pcq_t;
static pcq_t g_pcq;

static uint16_t g_pcql[2];
static int g_pcql_on = 0;

typedef struct { uint32_t club; int pts, w, gd, gf, ga, pos, mp; } col_row_t;

static void* col_blk(void) { return orc_blk(); }

static unsigned char* col_matches(uint32_t* cap)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0x88 || cs[0] != 0x81 || cs[1] != 0xff) return 0;
  uint32_t base = *(const uint32_t*)(bs + 3);
  *cap = *(const uint32_t*)(cs + 2);
  unsigned char* blk = (unsigned char*)col_blk();
  if (!blk || !*cap || *cap > 200000) return 0;
  return blk + base;
}

/* Count matches for reclasificación / group standings (Difutbol rules) */
static void col_count(col_row_t* rows, int n, const uint16_t* regs, int nr, int year, uint16_t kreg,
                      const uint8_t* kinds, int nk, int normal_only)
{
  for (int i = 0; i < n; i++) rows[i].pts = rows[i].w = rows[i].gd = rows[i].gf = rows[i].ga = rows[i].mp = 0;
  uint32_t cap = 0;
  unsigned char* mt = col_matches(&cap);
  if (!mt) return;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) || *(const uint16_t*)(m + 8) != year) continue;
    uint16_t r = *(const uint16_t*)(m + 4);
    int mine = 0;
    for (int k = 0; k < nr; k++) mine |= regs[k] == r;
    if (!mine) continue;
    if (nk && r == kreg) {
      int in = 0;
      for (int q = 0; q < nk && !in; q++) {
        unsigned char* rnd = ko_round(kreg, kinds[q]);
        int ns = ko_slots(rnd);
        for (int s = 0; s < ns && s < 16 && !in; s++) {
          const uint16_t* ids = (const uint16_t*)(ko_slot(rnd, s) + 2);
          in = ids[0] == *(const uint16_t*)m || ids[1] == *(const uint16_t*)m;
        }
      }
      if (!in) continue;
    }
    uint32_t side[2] = { *(const uint32_t*)(m + 0x14), *(const uint32_t*)(m + 0x18) };
    int g[2] = { m[0x1c] + (normal_only ? 0 : m[0x1d]), m[0x1f] + (normal_only ? 0 : m[0x20]) };
    for (int j = 0; j < 2; j++)
      for (int k = 0; k < n; k++)
        if (same_club(rows[k].club, side[j])) {
          int me = g[j], them = g[1 - j];
          rows[k].mp++;
          rows[k].pts += me > them ? 3 : me == them ? 1 : 0;
          rows[k].w += me > them;
          rows[k].gd += me - them;
          rows[k].gf += me;
          rows[k].ga += them;
        }
  }
}

/* Difutbol 2026 tie-breakers:
 * 1. Points
 * 2. Most wins (Partidos ganados)
 * 3. Goal difference (Diferencia de goles)
 * 4. Goal average (Promedio de goles: GF / GA, avoiding division by zero via cross-multiplication)
 * 5. Goals scored (Goles a favor)
 * 6. Fewest goals conceded (Menor número de goles en contra)
 */
static int col_better(const col_row_t* a, const col_row_t* b)
{
  if (a->pts != b->pts) return a->pts > b->pts;
  if (a->w != b->w) return a->w > b->w;
  if (a->gd != b->gd) return a->gd > b->gd;
  /* Goal average: a->gf / a->ga > b->gf / b->ga  <=>  a->gf * b->ga > b->gf * a->ga */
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

static void col_sort(col_row_t* r, int n)
{
  for (int a = 1; a < n; a++)
    for (int b = a; b > 0 && col_better(&r[b], &r[b - 1]); b--) {
      col_row_t t = r[b];
      r[b] = r[b - 1];
      r[b - 1] = t;
    }
}

/* Difutbol 2026 group quota rule based on group club count:
 *   4..6 clubs  -> top 2 qualify
 *   7..8 clubs  -> top 3 qualify
 *   9..10 clubs -> top 4 qualify
 *   11..12+     -> top 5 qualify
 *
 * The real 2026 cup hands out 88 of those places, but the game bracket is 64 clubs. We send the
 * top two of every group (54) plus the ten best third-placed by reclasificación = 64, so the
 * seven-round bracket still has its eight-tie Cuarta fase (octavos), which is the round the
 * 15-promotion rule is defined on. All 27 real groups and their 221 clubs still take part.
 */
static int col_group_quota(uint16_t greg)
{
  (void)greg;
  return 2;
}

static int col_make_kind(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2, const char* what)
{
  kc_create_fn mk = (kc_create_fn)(uintptr_t)(g_base + CREATE_RVA);
  struct { uint32_t* b; uint32_t* e; uint32_t* c; } vec = { cl, cl + n, cl + n };
  int made = 0;
  for (unsigned t = 0; t < n / 2 && t < 16; t++) {
    if (d2) { made += mk(0, &vec, reg, kind, 0, t) != 0; made += mk(0, &vec, reg, kind, 1, t) != 0; }
    else made += mk(0, &vec, reg, kind, 2, t) != 0;
  }
  unsigned char* rnd = ko_round(reg, kind);
  int k = ko_slots(rnd);
  static unsigned char ctx[256];
  for (int s = 0; s < k && s < 16; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    if (2 * t + 1 >= n) continue;
    uint32_t h = cl[2 * t], a = cl[2 * t + 1];
    uint16_t* ids = (uint16_t*)(sl + 2);
    sl[0] = h; sl[1] = a;
    unsigned char* m1 = ko_match(ids[0], reg);
    unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_match(ids[1], reg);
    if (m1) { *(uint32_t*)(m1 + 0x14) = h; *(uint32_t*)(m1 + 0x18) = a; }
    if (m2) { *(uint32_t*)(m2 + 0x14) = a; *(uint32_t*)(m2 + 0x18) = h; }
    if (m1) ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(ctx, d1, *(uint32_t*)m1);
    if (m2) ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(ctx, d2, *(uint32_t*)m2);
    if (s < 2 || n <= 8)
      logf("fl26swiss:   %s reg %u kind %#x tie %2u: %08x v %08x, matches %u/%u", what, (unsigned)reg, kind, t, h, a,
           (unsigned)ids[0], (unsigned)ids[1]);
  }
  return made;
}

static void col_new_edition(uint16_t reg, const uint8_t* kinds, int nk, int year, const char* what)
{
  int emptied = 0;
  for (int i = 0; i < nk; i++) {
    if (!kinds[i]) continue;
    unsigned char* rnd = ko_round(reg, kinds[i]);
    int k = ko_slots(rnd);
    if (k < 1 || orc_fresh(reg, rnd, year)) continue;
    for (int s = 0; s < k && s < 16; s++) memset(ko_slot(rnd, s), 0xff, 32);
    *(uint32_t*)(rnd + 0x204) &= ~0x3ffffffu;
    emptied++;
  }
  if (emptied) logf("fl26swiss: %s -- a new edition: %d round record(s) of reg %u emptied", what, emptied, (unsigned)reg);
}

static void col_list(uint16_t reg, const uint32_t* cl, unsigned n) { orc_list(reg, cl, n > 48 ? 48 : n); }
static int col_league_over(uint16_t reg)
{
  int m = ccup_matches(reg), u = ccup_unplayed(reg);
  return m > 0 && u == 0;
}

/* ---------- Colombia Primera C Knockout ---------- */
__declspec(dllexport) int fl26_col_pcko(const uint32_t* v, int n)
{
  g_pc.on = 0;
  if (!v || n < 2) return 0;
  int p = 0;
  g_pc.reg = (uint16_t)v[p++];
  g_pc.ng = (int)v[p++];
  if (g_pc.ng < 1 || g_pc.ng > COL_MAXG || n != 2 + g_pc.ng + COL_ROUNDS + 2 * COL_ROUNDS) {
    logf("fl26swiss: pcko -- bad line (%d values, %d groups)", n, g_pc.ng);
    return 0;
  }
  for (int g = 0; g < g_pc.ng; g++) g_pc.g[g] = (uint16_t)v[p++];
  for (int r = 0; r < COL_ROUNDS; r++) g_pc.fill[r] = (uint16_t)v[p++];
  for (int r = 0; r < COL_ROUNDS; r++) {
    g_pc.day[r][0] = (uint16_t)v[p++];
    g_pc.day[r][1] = (uint16_t)v[p++];
  }
  for (int r = 0; r < COL_ROUNDS; r++) g_pc.made[r] = -1000;
  g_pc.champ_year = -1000;
  g_pc.on = 1;
  logf("fl26swiss: pcko -- Primera C Colombia knockout on reg %u: %d groups (%u..%u), 7 two-legged rounds, "
       "days %u..%u", (unsigned)g_pc.reg, g_pc.ng, (unsigned)g_pc.g[0], (unsigned)g_pc.g[g_pc.ng - 1],
       (unsigned)g_pc.day[0][0], (unsigned)g_pc.day[COL_ROUNDS - 1][1]);
  return 1;
}

static int pc_round_fresh(int r, int year)
{
  int any = 0;
  for (int c = 0; c < 2 && COL_KIND[r][c]; c++) any |= orc_fresh(g_pc.reg, ko_round(g_pc.reg, COL_KIND[r][c]), year);
  return any;
}

/* Two-legged tie winner: Difutbol uses penalty shootouts (orc_tie_winner) on level aggregate */
static uint32_t pc_tie_winner(const uint32_t* sl)
{
  const uint16_t* ids = (const uint16_t*)(sl + 2);
  unsigned char* m1 = ko_match(ids[0], g_pc.reg);
  unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_match(ids[1], g_pc.reg);
  if (!m1 || !(m1[7] & 0x40) || (ids[1] != 0xffff && (!m2 || !(m2[7] & 0x40)))) return 0;
  return orc_tie_winner(sl, g_pc.reg);
}

static int pc_round(int r, int year, uint32_t (*t)[3])
{
  int n = 0;
  for (int c = 0; c < 2 && COL_KIND[r][c]; c++) {
    unsigned char* rnd = ko_round(g_pc.reg, COL_KIND[r][c]);
    if (!orc_fresh(g_pc.reg, rnd, year)) continue;
    int k = ko_slots(rnd);
    for (int s = 0; s < k && s < 16; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      int i = 16 * c + (int)((sl[3] >> 22) & 0x1f);
      if (i >= 32) return -1;
      t[i][0] = canon_club(sl[0]);
      t[i][1] = canon_club(sl[1]);
      uint32_t w = pc_tie_winner(sl);
      if (!(w >> 14)) return -1;
      t[i][2] = canon_club(w);
      n++;
    }
  }
  return n;
}

static int pc_need(int r) { static const int N[COL_ROUNDS] = { 32, 16, 8, 4, 2, 2, 1 }; return N[r]; }

/* Reclasificación order of cl[0..n) across all regional groups + knockout rounds */
static void pc_by_campaign(uint32_t* cl, int n, int year)
{
  col_row_t rows[64];
  uint16_t regs[COL_MAXG + 1];
  int nr = 0;
  for (int g = 0; g < g_pc.ng; g++) regs[nr++] = g_pc.g[g];
  regs[nr++] = g_pc.reg;
  int lim = n < 64 ? n : 64;
  for (int i = 0; i < lim; i++) { rows[i].club = cl[i]; rows[i].pos = i; }
  col_count(rows, lim, regs, nr, year, 0, 0, 0, 0);
  col_sort(rows, lim);
  for (int i = 0; i < lim; i++) cl[i] = rows[i].club;
}

/* Better reclasificación plays leg 2 at home (leg 1 home is cl[0]) */
static void pc_pair(uint32_t* out, uint32_t a, uint32_t b, int year)
{
  uint32_t x[2] = { a, b };
  pc_by_campaign(x, 2, year);
  out[0] = x[1];
  out[1] = x[0];
}

static uint32_t pc_place(int g, int pos)
{
  const char* how = "";
  uint32_t c = cwc_club(g_pc.g[g], pos + 1, &how);
  return c ? canon_club(c) : 0;
}

static void pc_make(int r, uint32_t* cl, unsigned n, int year)
{
  if (r == 0) {
    static const uint8_t ALL[] = { 0x20, 0x21, 0x30, 0x2e, 0x33, 0x31, 0x34, 0x35 };
    col_new_edition(g_pc.reg, ALL, sizeof ALL, year, "pcko");
    orc_register(g_pc.reg, year, "pcko");
  }
  int made = 0, kinds = 0;
  for (unsigned off = 0; off < n; off += 32) {
    if (kinds >= 2 || !COL_KIND[r][kinds]) break;
    made += col_make_kind(g_pc.reg, COL_KIND[r][kinds++], cl + off, n - off < 32 ? n - off : 32, g_pc.day[r][0], g_pc.day[r][1], "pcko");
  }
  g_pc.made[r] = year;
  col_list(g_pc.reg, cl, n);
  logf("fl26swiss: pcko -- day %d: %s made, %u ties, %d match(es)", today(), COL_NAME[r], n / 2, made);
  sched_rebuild("pcko round made");
}

static void pcko_tick(void)
{
  if (!g_pc.on || !g_base) return;
  int d = today(), year = orc_cal_year();
  if (d < 1 || year < 0) return;
  static int tried = -100000;
  if (tried == abs_day()) return;
  tried = abs_day();

  for (int r = 0; r < COL_ROUNDS; r++) {
    if (g_pc.made[r] == year || d < g_pc.fill[r] || d >= g_pc.day[r][0]) continue;
    if (pc_round_fresh(r, year)) { g_pc.made[r] = year; continue; }

    uint32_t cl[64];
    unsigned n = 0;
    uint32_t t[32][3];

    if (r == 0) {
      int over = 1;
      for (int g = 0; g < g_pc.ng; g++) over &= col_league_over(g_pc.g[g]);
      if (!over) continue;

      /* Top two of each real group plus the ten best third-placed = 64 clubs into Segunda Fase */
      uint32_t qual[64], pool[64];
      int nq = 0, np = 0;
      for (int g = 0; g < g_pc.ng; g++) {
        int q = col_group_quota(g_pc.g[g]);
        for (int pos = 0; pos < q && nq < 64; pos++) {
          uint32_t c = pc_place(g, pos);
          if (c) qual[nq++] = c;
        }
        /* The third place of each group enters the lucky-loser pool (best ten go through) */
        uint32_t extra = pc_place(g, q);
        if (extra && np < 64) pool[np++] = extra;
      }
      if (nq < 64 && np > 0) {
        pc_by_campaign(pool, np, year);
        for (int i = 0; i < np && nq < 64; i++) qual[nq++] = pool[i];
      }
      if (nq < 64) {
        logf("fl26swiss: pcko -- only %d clubs qualified for Segunda Fase (need 64); not made", nq);
        g_pc.made[r] = year;
        continue;
      }
      /* Seed top 32 vs bottom 32 by reclasificación (1v64, 2v63, ...) */
      pc_by_campaign(qual, 64, year);
      for (int i = 0; i < 32; i++) {
        cl[n++] = qual[63 - i]; /* Leg 1 home (lower seed) */
        cl[n++] = qual[i];      /* Leg 2 home (higher seed) */
      }
    } else if (r == 1 || r == 2 || r == 3) {
      int nt = pc_round(r - 1, year, t);
      if (nt != pc_need(r - 1)) continue;
      for (int i = 0; i + 1 < nt; i += 2) {
        pc_pair(cl + n, t[i][2], t[i + 1][2], year);
        n += 2;
      }
    } else if (r == 4) {
      /* Sexta fase: 3 winners from Quinta fase + 1 Mejor Perdedor (lucky loser) = 4 clubs (2 ties) */
      int nt = pc_round(3, year, t);
      if (nt < 3) continue;
      uint32_t w[4];
      int nw = 0;
      for (int i = 0; i < nt && nw < 3; i++) w[nw++] = t[i][2];
      if (nt == 3) {
        uint32_t losers[3];
        for (int i = 0; i < 3; i++) losers[i] = same_club(t[i][2], t[i][0]) ? t[i][1] : t[i][0];
        pc_by_campaign(losers, 3, year);
        w[nw++] = losers[0]; /* Mejor perdedor de quinta/sexta fase */
      } else {
        w[nw++] = t[3][2];
      }
      pc_by_campaign(w, 4, year);
      pc_pair(cl + n, w[0], w[3], year); n += 2;
      pc_pair(cl + n, w[1], w[2], year); n += 2;
    } else if (r == 5) {
      /* Semifinales: the 2 winners of Sexta fase + its 2 losers (mejor perdedor) = 4 clubs */
      int nt = pc_round(4, year, t);
      if (nt != 2) continue;
      uint32_t semi[4];
      semi[0] = t[0][2]; semi[1] = t[1][2];
      semi[2] = same_club(t[0][2], t[0][0]) ? t[0][1] : t[0][0];
      semi[3] = same_club(t[1][2], t[1][0]) ? t[1][1] : t[1][0];
      pc_by_campaign(semi, 4, year);
      pc_pair(cl + n, semi[0], semi[3], year); n += 2;
      pc_pair(cl + n, semi[1], semi[2], year); n += 2;
    } else {
      /* Gran Final */
      int nt = pc_round(5, year, t);
      if (nt != 2) continue;
      pc_pair(cl, t[0][2], t[1][2], year);
      n = 2;
    }

    if (n != 2u * (unsigned)pc_need(r)) {
      logf("fl26swiss: pcko -- %s has %u clubs; not made", COL_NAME[r], n);
      g_pc.made[r] = year;
      continue;
    }
    pc_make(r, cl, n, year);
  }

  if (g_pc.champ_year != year) {
    uint32_t t[32][3];
    if (pc_round(6, year, t) == 1) {
      g_pc.champ_year = year;
      logf("fl26swiss: pcko -- day %d: Primera C Colombia champion is %08x", d, t[0][2]);
    }
  }
}

/* The 15 that reach Primera C Especial: all eight clubs of octavos (Cuarta fase, r==2) except
 * the worst of its eight losers. A loser is worse by its tie's points, goal difference and goals,
 * then by its campaign's points per match (cross-multiplied, so no division), then by tie number. */
static int pc_octavos_promoted(int year, uint32_t* out, int cap)
{
  uint32_t t[32][3];
  if (cap < 15 || pc_round(2, year, t) != 8) return 0;
  unsigned char* rnd = ko_round(g_pc.reg, COL_KIND[2][0]);
  if (!rnd) return 0;
  uint16_t ids[8][2];
  int seen[8] = { 0 };
  for (int s = 0, k = ko_slots(rnd); s < k && s < 16; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    int i = (int)((sl[3] >> 22) & 0x1f);
    if (i >= 8) return 0;
    const uint16_t* mid = (const uint16_t*)(sl + 2);
    ids[i][0] = mid[0]; ids[i][1] = mid[1]; seen[i] = 1;
  }
  for (int i = 0; i < 8; i++) if (!seen[i]) return 0;

  pc_loser_t losers[8];
  uint32_t winners[8];
  for (int i = 0; i < 8; i++) {
    winners[i] = t[i][2];
    uint32_t lo = same_club(t[i][2], t[i][0]) ? t[i][1] : t[i][0];
    if (!(lo >> 14)) return 0;
    pc_loser_t* L = &losers[i];
    L->club = lo; L->slot = i; L->pts = L->gd = L->gf = L->camp_pts = L->camp_mp = 0;
    for (int leg = 0; leg < 2; leg++) {
      uint16_t id = ids[i][leg];
      if (id == 0xffff) continue;
      unsigned char* m = ko_match(id, g_pc.reg);
      if (!m || !(m[7] & 0x40) || *(const uint16_t*)(m + 8) != year) continue;
      uint32_t side[2] = { *(const uint32_t*)(m + 0x14), *(const uint32_t*)(m + 0x18) };
      int s = same_club(side[0], lo) ? 0 : same_club(side[1], lo) ? 1 : -1;
      if (s < 0) continue;
      int me = ko_goals(m, s), them = ko_goals(m, 1 - s);
      L->pts += me > them ? 3 : me == them ? 1 : 0;
      L->gd += me - them;
      L->gf += me;
    }
  }
  col_row_t rows[8];
  uint16_t regs[COL_MAXG + 1];
  int nr = 0;
  for (int g = 0; g < g_pc.ng; g++) regs[nr++] = g_pc.g[g];
  regs[nr++] = g_pc.reg;
  for (int i = 0; i < 8; i++) { rows[i].club = losers[i].club; rows[i].pos = i; }
  col_count(rows, 8, regs, nr, year, 0, 0, 0, 0);
  for (int i = 0; i < 8; i++) { losers[i].camp_pts = rows[i].pts; losers[i].camp_mp = rows[i].mp; }
  uint32_t take[15];
  int n = pc_pick_octavos(winners, losers, take, 15);
  if (n != 15) return 0;
  pc_by_campaign(take, 15, year);
  for (int i = 0; i < 15; i++) out[i] = take[i];
  return 15;
}

/* Top 30 clubs from 2026 Primera C qualify for Primera C1 (2027); later years use octavos */
static int pc_promoted(int year, uint32_t* out, int cap)
{
  if (!g_pc.on) return 0;
  if (year != 2026) {
    int n = pc_octavos_promoted(year, out, cap);
    if (n) return n;
  }
  /* Gather all clubs from all groups and sort by overall 2026 campaign (reclasificación) */
  uint32_t all[256];
  int total = 0;
  for (int g = 0; g < g_pc.ng; g++) {
    unsigned char* rec = get_rec(g_pc.g[g]);
    if (!rec) continue;
    int cnt = (int)rec_count(rec);
    for (int i = 0; i < cnt && total < 256; i++) {
      uint32_t c = canon_club(rec_clubs(rec)[i]);
      if (c) all[total++] = c;
    }
  }
  if (total < 15) return 0;
  col_row_t rows[256];
  uint16_t regs[COL_MAXG + 1];
  int nr = 0;
  for (int g = 0; g < g_pc.ng; g++) regs[nr++] = g_pc.g[g];
  regs[nr++] = g_pc.reg;
  for (int i = 0; i < total; i++) { rows[i].club = all[i]; rows[i].pos = i; }
  col_count(rows, total, regs, nr, year, 0, 0, 0, 0);
  col_sort(rows, total);

  int take = (year == 2026) ? 30 : 15; /* 2026: top 30 to Primera C1; 2027+: top 15 from C2 to C1 */
  if (take > cap) take = cap;
  if (take > total) take = total;
  for (int i = 0; i < take; i++) out[i] = rows[i].club;
  return take;
}

static int pc_dates(uint64_t reg, void* vec, uint64_t* rv)
{
  if (!g_pc.on || (uint16_t)reg != g_pc.reg) return 0;
  *rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | 17, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* dd = (date_t*)v->b;
  size_t k = 0;
  for (int r = 0; r < COL_ROUNDS; r++)
    for (int c = 0; c < 2 && COL_KIND[r][c]; c++)
      for (int leg = 0; leg < 2 && k < have; leg++, k++) {
        dd[k].day = g_pc.day[r][leg];
        dd[k].round = COL_KIND[r][c];
        dd[k].kind = (uint32_t)leg;
      }
  v->e = v->b + k * sizeof(date_t);
  return 1;
}

/* ---------- Optional Quadrangulars & Grand Final (for C1 / Zona Finals) ---------- */
__declspec(dllexport) int fl26_col_cquad(const uint32_t* v, int n)
{
  g_pcq.on = 0;
  if (!v || n < 2) return 0;
  int p = 0;
  g_pcq.reg = (uint16_t)v[p++];
  g_pcq.freg = (uint16_t)v[p++];
  g_pcq.ns = (int)v[p++];
  if (g_pcq.ns < 1 || g_pcq.ns > PCQ_MAXS || n != 3 + g_pcq.ns + 1 + 6 + 2) {
    logf("fl26swiss: cquad -- bad line (%d values)", n);
    return 0;
  }
  for (int s = 0; s < g_pcq.ns; s++) g_pcq.src[s] = (uint16_t)v[p++];
  g_pcq.fill = (uint16_t)v[p++];
  for (int i = 0; i < 6; i++) g_pcq.day[i] = (uint16_t)v[p++];
  g_pcq.fday[0] = (uint16_t)v[p++];
  g_pcq.fday[1] = (uint16_t)v[p++];
  g_pcq.made = g_pcq.fmade = -1000;
  g_pcq.on = 1;
  return 1;
}

__declspec(dllexport) int fl26_col_cqleague(const uint32_t* v, int n)
{
  g_pcql_on = 0;
  if (!v || n != 2) return 0;
  g_pcql[0] = (uint16_t)v[0];
  g_pcql[1] = (uint16_t)v[1];
  g_pcql_on = 1;
  return 1;
}

static int col_reg_matches(uint16_t reg, int year, int* played)
{
  int tot = 0, pl = 0;
  uint32_t cap = 0;
  unsigned char* mt = col_matches(&cap);
  if (!mt) { if (played) *played = 0; return 0; }
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 4) != reg || *(const uint16_t*)(m + 8) != year) continue;
    tot++;
    pl += (m[7] & 0x40) != 0;
  }
  if (played) *played = pl;
  return tot;
}

static void col_set_list(uint16_t reg, const uint32_t* cl, unsigned n)
{
  uint32_t lst[8];
  unsigned k = n > 8 ? 8 : n;
  memcpy(lst, cl, sizeof(uint32_t) * k);
  u32vec va = { lst, lst + k, lst + k };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(reg, &va, 1);
  run_flush();
}

static int col_late_open(uint16_t reg)
{
  HMODULE j = GetModuleHandleA("fl26join.dll");
  typedef int (*open_fn)(uint32_t);
  open_fn f = j ? (open_fn)(void*)GetProcAddress(j, "fl26_join_late_open") : 0;
  return f ? f(reg) : 0;
}

static int pcq_sources(uint16_t* out)
{
  int k = 0;
  for (int s = 0; s < g_pcq.ns; s++) {
    unsigned char* rec = get_rec(g_pcq.src[s]);
    if (rec && rec_count(rec) >= 8) out[k++] = g_pcq.src[s];
  }
  return k;
}

static int pcq_members(int year, uint32_t q[2][4])
{
  if (g_pcql_on) {
    for (int g = 0; g < 2; g++) {
      unsigned char* rec = get_rec(g_pcql[g]);
      if (!rec || rec_count(rec) != 4 || col_reg_matches(g_pcql[g], year, 0) < 1) return 0;
      for (int i = 0; i < 4; i++) q[g][i] = canon_club(rec_clubs(rec)[i]);
    }
    return 1;
  }
  unsigned char* rnd = ko_round(g_pcq.reg, PCQ_KIND[0]);
  if (!orc_fresh(g_pcq.reg, rnd, year) || ko_slots(rnd) != 4) return 0;
  for (int s = 0; s < 4; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    if (t > 3) return 0;
    q[t / 2][2 * (t % 2)] = canon_club(sl[0]);
    q[t / 2][2 * (t % 2) + 1] = canon_club(sl[1]);
  }
  return 1;
}

static int pcq_table(int year, int g, const uint32_t* mem, col_row_t* rows)
{
  for (int i = 0; i < 4; i++) { rows[i].club = mem[i]; rows[i].pos = i; }
  uint16_t regs[1] = { g_pcql_on ? g_pcql[g] : g_pcq.reg };
  if (g_pcql_on) col_count(rows, 4, regs, 1, year, 0xffff, 0, 0, 1);
  else col_count(rows, 4, regs, 1, year, g_pcq.reg, PCQ_KIND, 3, 1);
  col_sort(rows, 4);
  return 1;
}

static int pcq_over(int year)
{
  if (g_pcql_on) {
    for (int g = 0; g < 2; g++) {
      int pl, t = col_reg_matches(g_pcql[g], year, &pl);
      if (t < 12 || pl < t) return 0;
    }
    return 1;
  }
  for (int k = 0; k < 3; k++) {
    unsigned char* rnd = ko_round(g_pcq.reg, PCQ_KIND[k]);
    if (!orc_fresh(g_pcq.reg, rnd, year)) return 0;
    for (int s = 0; s < ko_slots(rnd) && s < 16; s++) {
      const uint16_t* ids = (const uint16_t*)(ko_slot(rnd, s) + 2);
      for (int j = 0; j < 2; j++) {
        unsigned char* m = ids[j] == 0xffff ? 0 : ko_match(ids[j], g_pcq.reg);
        if (!m || !(m[7] & 0x40)) return 0;
      }
    }
  }
  return 1;
}

static void pcq_tick(void)
{
  if (!g_pcq.on || !g_base) return;
  int d = today(), year = orc_cal_year();
  if (d < 1 || year < 0) return;
  static int tried = -100000;
  if (tried == abs_day()) return;
  tried = abs_day();

  if (g_pcq.made != year && d >= g_pcq.fill && d < g_pcq.day[0]) {
    uint32_t q[2][4];
    if (pcq_members(year, q)) g_pcq.made = year;
    else {
      uint16_t src[PCQ_MAXS];
      int ns = pcq_sources(src), over = ns > 0;
      for (int s = 0; s < ns; s++) over &= col_league_over(src[s]);
      if (over) {
        const char* how = "";
        int ok = 1;
        if (ns == 1) {
          static const int P[2][4] = { { 1, 4, 5, 8 }, { 2, 3, 6, 7 } };
          for (int g = 0; g < 2; g++)
            for (int i = 0; i < 4; i++) {
              uint32_t c = cwc_club(src[0], P[g][i], &how);
              ok &= c != 0;
              q[g][i] = c ? canon_club(c) : 0;
            }
        } else {
          static const int P[2][4][2] = {
            { { 0, 1 }, { 1, 2 }, { 0, 3 }, { 1, 4 } },
            { { 1, 1 }, { 0, 2 }, { 1, 3 }, { 0, 4 } }
          };
          for (int g = 0; g < 2; g++)
            for (int i = 0; i < 4; i++) {
              uint32_t c = cwc_club(src[P[g][i][0]], P[g][i][1], &how);
              ok &= c != 0;
              q[g][i] = c ? canon_club(c) : 0;
            }
        }
        if (!ok) { g_pcq.made = year; }
        else if (g_pcql_on) {
          for (int g = 0; g < 2; g++) {
            col_set_list(g_pcql[g], q[g], 4);
            col_late_open(g_pcql[g]);
          }
          uint16_t ids[2] = { g_pcql[0], g_pcql[1] };
          struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { ids, ids + 2, ids + 2 };
          ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
          run_flush();
          g_pcq.made = year;
          sched_rebuild("cqleague registered");
        } else {
          static const uint8_t ALL[] = { 0x21, 0x22, 0x23 };
          col_new_edition(g_pcq.reg, ALL, sizeof ALL, year, "cquad");
          orc_register(g_pcq.reg, year, "cquad");
          static const int PR[3][2][2] = { { { 0, 1 }, { 2, 3 } }, { { 0, 2 }, { 1, 3 } }, { { 0, 3 }, { 1, 2 } } };
          for (int k = 0; k < 3; k++) {
            uint32_t cl[8];
            unsigned n = 0;
            for (int g = 0; g < 2; g++)
              for (int pr = 0; pr < 2; pr++) {
                cl[n++] = q[g][PR[k][pr][0]];
                cl[n++] = q[g][PR[k][pr][1]];
              }
            col_make_kind(g_pcq.reg, PCQ_KIND[k], cl, n, g_pcq.day[k], g_pcq.day[k + 3], "cquad");
          }
          uint32_t all[8];
          for (int i = 0; i < 8; i++) all[i] = q[i / 4][i % 4];
          col_list(g_pcq.reg, all, 8);
          g_pcq.made = year;
          sched_rebuild("cquad made");
        }
      }
    }
  }

  if (g_pcq.fmade != year && d >= g_pcq.day[5] && d < g_pcq.fday[0]) {
    unsigned char* rnd = ko_round(g_pcq.freg, 0x35);
    if (orc_fresh(g_pcq.freg, rnd, year)) g_pcq.fmade = year;
    else if (pcq_over(year)) {
      uint32_t q[2][4];
      col_row_t a[4], b[4];
      if (pcq_members(year, q)) {
        pcq_table(year, 0, q[0], a);
        pcq_table(year, 1, q[1], b);
        uint16_t src[PCQ_MAXS];
        int ns = pcq_sources(src);
        uint16_t regs[PCQ_MAXS + 2];
        int nr = 0;
        for (int s = 0; s < ns; s++) regs[nr++] = src[s];
        if (g_pcql_on) { regs[nr++] = g_pcql[0]; regs[nr++] = g_pcql[1]; }
        else regs[nr++] = g_pcq.reg;
        col_row_t f[2] = { { a[0].club, 0, 0, 0, 0, 0, 0 }, { b[0].club, 0, 0, 0, 0, 0, 1 } };
        if (g_pcql_on) col_count(f, 2, regs, nr, year, 0xffff, 0, 0, 1);
        else col_count(f, 2, regs, nr, year, g_pcq.reg, PCQ_KIND, 3, 1);
        col_sort(f, 2);
        uint32_t cl[2] = { f[1].club, f[0].club };
        static const uint8_t FK[] = { 0x35 };
        col_new_edition(g_pcq.freg, FK, 1, year, "cquad final");
        orc_register(g_pcq.freg, year, "cquad final");
        col_make_kind(g_pcq.freg, 0x35, cl, 2, g_pcq.fday[0], g_pcq.fday[1], "cquad final");
        col_list(g_pcq.freg, cl, 2);
        g_pcq.fmade = year;
        sched_rebuild("cquad final made");
      }
    }
  }
}

__declspec(dllexport) int fl26_col_promoted(uint32_t reg, uint32_t* out, int cap)
{
  int year = orc_cal_year();
  if (!out || cap < 15 || year < 0) return 0;
  int ispc = g_pc.on && reg == g_pc.reg;
  for (int g = 0; g < g_pc.ng && g_pc.on; g++) ispc |= reg == g_pc.g[g];
  for (int y = year; y >= year - 1; y--) {
    int n = ispc ? pc_promoted(y, out, cap) : 0;
    if (n) return n;
  }
  return 0;
}

__declspec(dllexport) int fl26_col_season_year(void)
{
  int y = orc_cal_year(), d = today();
  return y < 0 ? -1 : d < 60 ? y - 1 : y;
}

/* League shape transition (2027 Primera C1: 30 clubs; Primera C2: regional groups) */
#define COL_SHAPE_MAX 8
static uint16_t g_csh_reg[COL_SHAPE_MAX], g_csh_from[COL_SHAPE_MAX];
static uint8_t g_csh_clubs[COL_SHAPE_MAX], g_csh_legs[COL_SHAPE_MAX];
static int g_ncsh = 0;

__declspec(dllexport) int fl26_col_rshape(const uint32_t* v, int n)
{
  g_ncsh = 0;
  for (int i = 0; v && i + 3 < n && g_ncsh < COL_SHAPE_MAX; i += 4) {
    g_csh_reg[g_ncsh] = (uint16_t)v[i];
    g_csh_from[g_ncsh] = (uint16_t)v[i + 1];
    g_csh_clubs[g_ncsh] = (uint8_t)v[i + 2];
    g_csh_legs[g_ncsh] = (uint8_t)v[i + 3];
    g_ncsh++;
  }
  return g_ncsh;
}

static void col_shape(uint16_t reg, const char* when)
{
  for (int k = 0; k < g_ncsh; k++) {
    if (g_csh_reg[k] != reg) continue;
    unsigned char* rec = get_rec(reg);
    if (!rec) return;
    int year = *(uint16_t*)(rec + 0x2fc);
    if (year < 1900 || year > 2999 || year < g_csh_from[k]) return;
    uint32_t a = *(uint32_t*)(rec + 0x308), b = *(uint32_t*)(rec + 0x30c);
    uint32_t na = (a & ~(7u << 29)) | ((uint32_t)(g_csh_legs[k] & 7) << 29), nb = (b & ~0x7fu) | (g_csh_clubs[k] & 0x7f);
    if (na == a && nb == b) return;
    *(uint32_t*)(rec + 0x308) = na;
    *(uint32_t*)(rec + 0x30c) = nb;
    logf("fl26swiss: rshape -- reg %u set to %u clubs x %u for %d (%s, day %d)", (unsigned)reg,
         (unsigned)g_csh_clubs[k], (unsigned)g_csh_legs[k], year, when, today());
    return;
  }
}

static void colombia_tick(void)
{
  for (int k = 0; k < g_ncsh; k++) col_shape(g_csh_reg[k], "day");
  pcko_tick();
  pcq_tick();
}

static int col_cp_reg(int cp)
{
  if (cp == CP_COL_BASE && g_pc.on) return g_pc.reg;
  if (cp == CP_COL_BASE + 1 && g_pcq.on && !g_pcql_on) return g_pcq.reg;
  if (cp == CP_COL_BASE + 2 && g_pcq.on) return g_pcq.freg;
  return 0xffff;
}

static int col_cp_of(uint16_t reg)
{
  for (int k = 0; k < 3; k++) if (col_cp_reg(CP_COL_BASE + k) == reg) return CP_COL_BASE + k;
  return -1;
}

static int col_cp_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max)
{
  int n = 0, r0 = col_cp_reg(cp);
  if (r0 == 0xffff) return 0;
  uint8_t ks[16], rs[16];
  int nk = 0;
  if (cp == CP_COL_BASE) {
    for (int r = 0; r < COL_ROUNDS; r++)
      for (int c = 0; c < 2; c++)
        if (COL_KIND[r][c]) { ks[nk] = COL_KIND[r][c]; rs[nk++] = (uint8_t)r; }
  } else if (cp == CP_COL_BASE + 1) {
    for (int r = 0; r < 3; r++) { ks[nk] = PCQ_KIND[r]; rs[nk++] = (uint8_t)r; }
  } else {
    ks[nk] = 0x35;
    rs[nk++] = 0;
  }
  for (int i = 0; i < nk && n < max; i++) {
    unsigned char* rnd = ko_round((uint16_t)r0, ks[i]);
    if (ko_slots(rnd) < 1) continue;
    unsigned char* m = ko_match(*(uint16_t*)(ko_slot(rnd, 0) + 2), (uint16_t)r0);
    if (!m || *(uint16_t*)(m + 4) != r0) continue;
    reg[n] = (uint16_t)r0;
    kind[n] = ks[i];
    round[n] = rs[i];
    n++;
  }
  return n;
}
