#ifndef COL_OCTAVOS_RULE_H
#define COL_OCTAVOS_RULE_H

#include <stdint.h>

/* A club knocked out in octavos (Cuarta fase). Its campaign rate is compared by cross
 * multiplication, so a club that played fewer matches does not need a division. */
typedef struct { uint32_t club; int pts, gd, gf, camp_pts, camp_mp, slot; } pc_loser_t;

static int pc_loser_worse(const pc_loser_t* a, const pc_loser_t* b)
{
  if (a->pts != b->pts) return a->pts < b->pts;
  if (a->gd != b->gd) return a->gd < b->gd;
  if (a->gf != b->gf) return a->gf < b->gf;
  long long lhs = (long long)a->camp_pts * b->camp_mp;
  long long rhs = (long long)b->camp_pts * a->camp_mp;
  if (lhs != rhs) return lhs < rhs;
  return a->slot < b->slot;
}

/* Every club that reached octavos goes up except the worst of the eight losers. */
static int pc_pick_octavos(const uint32_t* winners, const pc_loser_t* losers, uint32_t* out, int cap)
{
  if (cap < 15) return 0;
  int worst = 0;
  for (int i = 1; i < 8; i++)
    if (pc_loser_worse(&losers[i], &losers[worst])) worst = i;
  for (int i = 0; i < 8; i++) out[i] = winners[i];
  int n = 8;
  for (int i = 0; i < 8; i++) if (i != worst) out[n++] = losers[i].club;
  return n;
}

#endif
