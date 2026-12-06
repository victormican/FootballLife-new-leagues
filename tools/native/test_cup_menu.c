#undef NDEBUG
#include <assert.h>
#include <stdlib.h>
#include "fl26cup.c"

int main(void)
{
  cup_vector v;
  v.begin = calloc(13, sizeof(cup_item));
  v.end = v.begin + 10;
  v.cap = v.begin + 13;
  for (int i = 0; i < 10; i++) {
    v.begin[i].cid = (unsigned)i + 1;
    v.begin[i].reg = 17;
    v.begin[i].rest[0] = 33;
  }
  uint16_t ids[1500], regs[1500];
  for (int i = 0; i < 1500; i++) { ids[i] = i + 1; regs[i] = (uint16_t)(100 + i); }
  assert(fl26_cup_configure(ids, regs, 1500) == 1500);
  assert(append_cups(&v) == 1490);
  assert(v.end - v.begin == 1500 && v.cap - v.end == 16);
  assert(v.cap == g_grown + g_grown_cap);
  for (int i = 0; i < 1500; i++) {
    assert(v.begin[i].cid == (unsigned)i + 1);
    assert(v.begin[i].reg == (i < 10 ? 17 : (unsigned)(100 + i)));
    assert(v.begin[i].rest[0] == 33);  /* appended rows copy the first item's template */
  }
  assert(append_cups(&v) == 0);
  uint16_t duplicate[] = {1, 1, 2, 4095}, dupregs[] = {11, 12, 13, 0xffff};
  assert(fl26_cup_configure(duplicate, dupregs, 4) == 3);
  assert(append_cups(&v) == 1 && v.end[-1].cid == 4095 && v.end[-1].reg == 0xffff);
  uint16_t invalid[] = {4096}, rule[] = {1};
  assert(fl26_cup_configure(invalid, rule, 1) == -2 && g_count == 3);
  assert(fl26_cup_configure(NULL, rule, 1) == -1);
  assert(fl26_cup_configure(rule, NULL, 1) == -1);
  cup_vector corrupt = {v.begin, v.begin, (cup_item*)((char*)v.begin + 1)};
  assert(append_cups(&corrupt) == -1);
  cup_vector empty = {0};
  assert(append_cups(&empty) == 3);
  assert(empty.begin[0].cid == 1 && empty.begin[0].reg == 11 && empty.begin[0].rest[0] == 0);
  puts("cup vector: 1500 rows, wide ids, dedup, repeated visits, empty/corrupt vectors OK");
  return 0;
}
