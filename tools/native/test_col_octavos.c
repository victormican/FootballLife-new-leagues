/* zig cc -target x86_64-windows-gnu -o test_col_octavos.exe test_col_octavos.c
 * The "every octavista but the worst loser goes up" rule, without the game's tables. */
#include "col_octavos_rule.h"
#include <stdio.h>

static int failures = 0;

static void ok(int cond, const char* what)
{
  printf("%s %s\n", cond ? "ok  " : "FAIL", what);
  if (!cond) failures++;
}

static pc_loser_t loser(uint32_t club, int pts, int gd, int gf, int camp_pts, int camp_mp, int slot)
{
  pc_loser_t L;
  L.club = club; L.pts = pts; L.gd = gd; L.gf = gf;
  L.camp_pts = camp_pts; L.camp_mp = camp_mp; L.slot = slot;
  return L;
}

static int has(const uint32_t* v, int n, uint32_t club)
{
  for (int i = 0; i < n; i++) if (v[i] == club) return 1;
  return 0;
}

int main(void)
{
  pc_loser_t a[8], b[8], c[8], d[8], e[8];
  for (int i = 0; i < 8; i++) {
    a[i] = loser(100 + i, 1, 0, 1, 30, 10, i);
    b[i] = loser(200 + i, 1, 0, 1, 30, 10, i);
    c[i] = loser(300 + i, 1, 0, 1, 30, 10, i);
    d[i] = loser(400 + i, 1, 0, 1, 30, 10, i);
    e[i] = loser(500 + i, 1, 0, 1, 30, 10, i);
  }
  a[3].pts = 0;
  ok(pc_loser_worse(&a[3], &a[0]), "fewer tie points is worse");
  b[5].gd = -2;
  ok(pc_loser_worse(&b[5], &b[0]), "worse tie goal difference");
  c[6].gf = 0;
  ok(pc_loser_worse(&c[6], &c[0]), "fewer tie goals scored");
  d[2].camp_pts = 21; d[2].camp_mp = 10;   /* 2.1 points per match */
  ok(pc_loser_worse(&d[2], &d[0]), "lower campaign rate is worse (cross multiplied)");
  ok(pc_loser_worse(&e[1], &e[7]), "all level: the earlier tie is worse (stable)");

  uint32_t w[8], out[15];
  for (int i = 0; i < 8; i++) w[i] = 1000 + i;
  a[3].pts = 1;
  a[1].gd = -5;                            /* the one excluded */
  int n = pc_pick_octavos(w, a, out, 15);
  ok(n == 15, "fifteen promoted");
  int all = 1;
  for (int i = 0; i < 8; i++) all &= has(out, n, w[i]);
  for (int i = 0; i < 8; i++) if (i != 1) all &= has(out, n, a[i].club);
  ok(all, "all eight octavistas and seven losers, the worst excluded");
  ok(!has(out, n, a[1].club), "the worst loser is not promoted");
  int unique = 1;
  for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) unique &= out[i] != out[j];
  ok(unique, "no club repeated");
  ok(pc_pick_octavos(w, a, out, 14) == 0, "cap below fifteen refuses to decide");

  printf("%s\n", failures ? "FAILED" : "ALL OK");
  return failures ? 1 : 0;
}
