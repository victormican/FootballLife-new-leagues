#undef NDEBUG
#include <assert.h>
#include <stdlib.h>
#include "fl26cup.c"

static int allocations, releases, fail_alloc;

static void* test_alloc(int* pool, size_t bytes, size_t align, size_t extra)
{
  assert(*pool == 2 && align == 0x10 && extra == 0x10);
  if (fail_alloc) return NULL;
  allocations++;
  return malloc(bytes);
}

static void test_free(int* pool, void* p)
{
  assert(*pool == 2);
  releases++;
  free(p);
}

int main(void)
{
  g_alloc = test_alloc;
  g_free = test_free;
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
  assert(v.end - v.begin == 1500 && v.cap == v.end);
  for (int i = 0; i < 1500; i++) {
    assert(v.begin[i].cid == (unsigned)i + 1);
    assert(v.begin[i].reg == (i < 10 ? 17 : (unsigned)(100 + i)));
    assert(v.begin[i].rest[0] == 33);
  }
  assert(allocations == 1 && releases == 1);
  assert(append_cups(&v) == 0 && allocations == 1);
  uint16_t duplicate[] = {1, 1, 2, 4095}, dupregs[] = {11, 12, 13, 0xffff};
  assert(fl26_cup_configure(duplicate, dupregs, 4) == 3);
  fail_alloc = 1;
  cup_item* old = v.begin;
  assert(append_cups(&v) == -3 && v.begin == old && v.end - v.begin == 1500);
  fail_alloc = 0;
  assert(append_cups(&v) == 1 && v.end[-1].cid == 4095 && v.end[-1].reg == 0xffff);
  uint16_t invalid[] = {4096}, rule[] = {1};
  assert(fl26_cup_configure(invalid, rule, 1) == -2 && g_count == 3);
  assert(fl26_cup_configure(NULL, rule, 1) == -1);
  assert(fl26_cup_configure(rule, NULL, 1) == -1);
  cup_vector corrupt = {v.begin, v.begin, (cup_item*)((char*)v.begin + 1)};
  assert(append_cups(&corrupt) == -1);
  free(v.begin);
  cup_vector empty = {0};
  assert(append_cups(&empty) == 3);
  assert(empty.begin[0].cid == 1 && empty.begin[0].reg == 11 && empty.begin[0].rest[0] == 0);
  free(empty.begin);
  puts("cup vector: 1500 rows, wide ids, dedup, repeated visits, allocation failure, empty/corrupt vectors OK");
  return 0;
}
