/* fl26cup -- the Cup mode list, with the world's own competitions appended.
 *
 * MenuModeCupSelect keeps its rows in a 12-byte-item vector at this+0x90/0x98/0xa0.
 * The handler appends every cid of fl26cups.txt (12 bytes: cid, regulation id, rest),
 * grows the vector with a VirtualAlloc buffer and calls the native init.  The vector's
 * destructor is redirected to forget the vector before the game's pool frees it, so the
 * buffer is never handed to a pool that does not own it.
 *
 * Build: sh tools/native/build-cup.sh (or zig cc -shared -target x86_64-windows-gnu).
 */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>

#define MAX_CUPS 4096
#define CUPSEL_VT_RVA 0x2692d18
#define CUPSEL_INIT_RVA 0xb1c990

typedef struct { uint32_t cid; uint16_t reg; unsigned char rest[6]; } cup_item;
typedef struct { cup_item *begin, *end, *cap; } cup_vector;
typedef char (*cup_init_fn)(void*, uint64_t, uint64_t, uint64_t);

static uintptr_t g_base;
static cup_init_fn g_init;
static cup_item* g_grown;
static size_t g_grown_cap;
static uint16_t g_cids[MAX_CUPS];
static uint16_t g_regs[MAX_CUPS];
static size_t g_count;
/* Select Team filter: with a list loaded only these club ids stay in its rows. */
static uint32_t g_teams[4096];
static size_t g_team_count;
/* Which menu is asking for rows. The catalog can name itself ("menu copa") and every row can
   say where it must not appear ("hide=copa,liga"). 0 = no filter, 1 = copa, 2 = liga, 4 = ml. */
static unsigned g_menu_mask = 1;
static const struct { const char* name; unsigned bit; } MENUS[] = {
  { "copa", 1 }, { "liga", 2 }, { "ml", 4 }, { "all", 7 },
};
static char g_log_path[MAX_PATH];
static char g_catalog_path[MAX_PATH];
static char g_log[65536];
static size_t g_log_len;
static int g_installed;
static void* g_selected_menu;
static uint32_t g_selected_index = UINT32_MAX;
static uint32_t g_selected_cid = UINT32_MAX;
static uint32_t g_pending_cid = UINT32_MAX;

static void log_line(const char* fmt, ...)
{
  char line[512];
  va_list args;
  va_start(args, fmt);
  int n = vsnprintf(line, sizeof line - 1, fmt, args);
  va_end(args);
  if (n <= 0) return;
  if (n >= (int)sizeof line - 1) n = sizeof line - 2;
  line[n++] = '\n';
  if (g_log_len + (size_t)n < sizeof g_log) {
    memcpy(g_log + g_log_len, line, n);
    g_log_len += n;
  }
  if (!g_log_path[0]) return;
  HANDLE file = CreateFileA(g_log_path, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                           NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
  if (file != INVALID_HANDLE_VALUE) {
    DWORD written;
    WriteFile(file, line, (DWORD)n, &written, NULL);
    CloseHandle(file);
  }
}

static int readable(const void* p, size_t n)
{
  MEMORY_BASIC_INFORMATION info;
  uintptr_t start = (uintptr_t)p;
  if (!p || !VirtualQuery(p, &info, sizeof info) || info.State != MEM_COMMIT ||
      (info.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return 0;
  uintptr_t end = (uintptr_t)info.BaseAddress + info.RegionSize;
  return start <= end && n <= end - start;
}

static int vector_size(const cup_vector* v, size_t* size, size_t* capacity)
{
  uintptr_t b = (uintptr_t)v->begin, e = (uintptr_t)v->end, c = (uintptr_t)v->cap;
  if (!b && !e && !c) { *size = *capacity = 0; return 1; }
  if (!b || e < b || c < e || (e - b) % sizeof(cup_item) ||
      (c - b) % sizeof(cup_item) || c - b > MAX_CUPS * sizeof(cup_item)) return 0;
  *size = (e - b) / sizeof(cup_item);
  *capacity = (c - b) / sizeof(cup_item);
  return readable(v->begin, c - b);
}

static int append_cups(cup_vector* v)
{
  size_t size, capacity;
  if (!vector_size(v, &size, &capacity)) return -1;
  unsigned char seen[MAX_CUPS] = {0};
  for (size_t i = 0; i < size; i++)
    if (v->begin[i].cid < MAX_CUPS) seen[v->begin[i].cid] = 1;
  size_t missing = 0;
  for (size_t i = 0; i < g_count; i++)
    if (!seen[g_cids[i]]) missing++;
  if (size + missing > MAX_CUPS) return -2;
  if (!missing) return 0;
  cup_item first = size ? v->begin[0] : (cup_item){0};
  if (capacity < size + missing) {
    size_t wanted = size + missing + 16;
    if (wanted > g_grown_cap) {
      cup_item* bigger = VirtualAlloc(NULL, wanted * sizeof(cup_item),
                                      MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
      if (!bigger) return -3;
      g_grown = bigger;
      g_grown_cap = wanted;
    }
    if (size) memcpy(g_grown, v->begin, size * sizeof(cup_item));
    v->begin = g_grown;
    v->end = g_grown + size;
    v->cap = g_grown + g_grown_cap;
    /* The old array may be inside the object or belong to the game's pool; the destructor
       is patched to forget the vector, so neither it nor this buffer is handed back. */
    log_line("grow: %u -> %u slots, VirtualAlloc (old array kept)", (unsigned)capacity, (unsigned)g_grown_cap);
  }
  for (size_t i = 0; i < g_count; i++) {
    uint16_t cid = g_cids[i];
    if (seen[cid]) continue;
    *v->end = first;
    v->end->cid = cid;
    v->end->reg = g_regs[i];
    v->end++;
    seen[cid] = 1;
  }
  return (int)missing;
}

static unsigned menu_bit(const char* name, size_t n)
{
  for (size_t i = 0; i < sizeof MENUS / sizeof MENUS[0]; i++)
    if (strlen(MENUS[i].name) == n && !strncmp(MENUS[i].name, name, n)) return MENUS[i].bit;
  return 0;
}

static int hidden_for_menu(const char* p, const char* end)
{
  while (p < end) {
    const char* q = p;
    while (q < end && *q != ',') q++;
    if (menu_bit(p, (size_t)(q - p)) & g_menu_mask) return 1;
    p = q < end ? q + 1 : end;
  }
  return 0;
}

static int load_catalog(void)
{
  HANDLE file = CreateFileA(g_catalog_path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                            NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
  if (file == INVALID_HANDLE_VALUE) return -1;
  DWORD size = GetFileSize(file, NULL);
  if (size == INVALID_FILE_SIZE || size > 4u * 1024u * 1024u) {
    CloseHandle(file);
    return -2;
  }
  char* text = malloc((size_t)size + 1);
  if (!text) {
    CloseHandle(file);
    return -3;
  }
  DWORD got = 0;
  BOOL ok = ReadFile(file, text, size, &got, NULL);
  CloseHandle(file);
  if (!ok) {
    free(text);
    return -4;
  }
  text[got] = 0;
  size_t count = 0;
  char* p = text;
  while (*p) {
    while (*p == ' ' || *p == '\t' || *p == '\r') p++;
    if (!strncmp(p, "menu", 4) && (p[4] == ' ' || p[4] == '\t')) {
      char* q = p + 5;
      while (*q == ' ' || *q == '\t') q++;
      char* e = q;
      while (*e && *e != ' ' && *e != '\t' && *e != '\r' && *e != '\n') e++;
      unsigned bit = menu_bit(q, (size_t)(e - q));
      if (bit) g_menu_mask = bit;
    }
    if (!strncmp(p, "cup", 3) && (p[3] == ' ' || p[3] == '\t')) {
      char* q = p + 4;
      unsigned long cid = strtoul(q, &q, 10);
      while (*q == ' ' || *q == '\t') q++;
      unsigned long reg = strtoul(q, &q, 10);
      const char* hide = strstr(p, "hide=");
      int skip = 0;
      if (hide) {
        const char* hs = hide + 5;
        const char* he = hs;
        while (*he && *he != ' ' && *he != '\t' && *he != '\r' && *he != '\n') he++;
        skip = hidden_for_menu(hs, he);
      }
      if (skip) {
        if (g_count < MAX_CUPS) log_line("catalog: cid %lu hidden for this menu", cid);
      }
      else if (cid > 0 && cid < 4096 && reg <= 65534 && count < MAX_CUPS) {
        g_cids[count] = (uint16_t)cid;
        g_regs[count] = (uint16_t)reg;
        count++;
      }
    }
    while (*p && *p != '\n') p++;
    if (*p) p++;
  }
  free(text);
  if (count) g_count = count;
  return (int)count;
}

static char cup_handler(void* self, uint64_t a, uint64_t b, uint64_t c)
{
  g_selected_menu = NULL;
  g_selected_index = g_selected_cid = g_pending_cid = UINT32_MAX;
  int catalog = load_catalog();
  log_line("enter: self=%p catalog=%d", self, catalog);
  if (!readable(self, 0xa8)) return g_init(self, a, b, c);
  cup_vector* v = (cup_vector*)((unsigned char*)self + 0x90);
  size_t before = 0, capacity = 0;
  vector_size(v, &before, &capacity);
  int added = append_cups(v);
  log_line("menu: self=%p before=%u added=%d requested=%u", self,
           (unsigned)before, added, (unsigned)g_count);
  char result = g_init(self, a, b, c);
  size_t after = 0;
  if (vector_size(v, &after, &capacity)) {
    size_t unresolved = 0;
    for (size_t i = 0; i < after; i++)
      if (v->begin[i].reg == 0xffff) unresolved++;
    log_line("menu: native init returned=%d items=%u capacity=%u unresolved=%u", result,
             (unsigned)after, (unsigned)capacity, (unsigned)unresolved);
    for (size_t i = 0; i < after && i < 16; i++)
      log_line("item: index=%u cid=%u reg=%u rest=%02x%02x%02x%02x%02x%02x", (unsigned)i,
               v->begin[i].cid, v->begin[i].reg, v->begin[i].rest[0], v->begin[i].rest[1],
               v->begin[i].rest[2], v->begin[i].rest[3], v->begin[i].rest[4], v->begin[i].rest[5]);
  }
  return result;
}

__declspec(dllexport) int fl26_cup_configure(const uint16_t* ids, const uint16_t* regs, int count)
{
  if (!ids || !regs || count < 0 || count > MAX_CUPS) return -1;
  for (int i = 0; i < count; i++)
    if (!ids[i] || ids[i] >= MAX_CUPS) return -2;
  unsigned char seen[MAX_CUPS] = {0};
  g_count = 0;
  for (int i = 0; i < count; i++)
    if (!seen[ids[i]]) {
      g_cids[g_count] = ids[i];
      g_regs[g_count] = regs[i];
      g_count++;
      seen[ids[i]] = 1;
    }
  log_line("catalog: %u unique competition ids", (unsigned)g_count);
  return (int)g_count;
}

__declspec(dllexport) int fl26_team_filter(const uint32_t* ids, int count)
{
  if (count < 0 || count > (int)(sizeof g_teams / sizeof g_teams[0])) return -1;
  g_team_count = 0;
  for (int i = 0; i < count; i++)
    if (ids[i]) g_teams[g_team_count++] = ids[i];
  log_line("teams: %u club(s) allowed in the Select Team rows", (unsigned)g_team_count);
  return (int)g_team_count;
}

__declspec(dllexport) int fl26_cup_log(char* out, int capacity)
{
  if (!out || capacity <= 1) return 0;
  size_t n = g_log_len < (size_t)capacity - 1 ? g_log_len : (size_t)capacity - 1;
  memcpy(out, g_log, n);
  out[n] = 0;
  memmove(g_log, g_log + n, g_log_len - n);
  g_log_len -= n;
  return (int)n;
}

static int matches(uintptr_t rva, const unsigned char* bytes, size_t count)
{
  const void* address = (const void*)(g_base + rva);
  return readable(address, count) && !memcmp(address, bytes, count);
}

/* The CupSelect destructor frees this+0x90 through the game's pool.  Our grown vector is a
   VirtualAlloc buffer, so the destructor is redirected to forget the vector first. */
static int patch_destructor(void)
{
  static const unsigned char original[12] = {
    0x48,0x8b,0x91,0x90,0x00,0x00,0x00,0x48,0x85,0xd2,0x74,0x2a };
  unsigned char* site = (unsigned char*)(g_base + 0xc6b207);
  if (!matches(0xc6b207, original, sizeof original)) return 2;
  unsigned char* cave = NULL;
  for (uintptr_t off = 0x20000000; off < 0x70000000; off += 0x04000000) {
    cave = VirtualAlloc((void*)(g_base + off), 128, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (cave) break;
  }
  if (!cave) return 3;
  size_t n = 0;
  const uint32_t offsets[3] = { 0x90, 0x98, 0xa0 };
  for (int i = 0; i < 3; i++) {
    cave[n++] = 0x48; cave[n++] = 0xc7; cave[n++] = 0x81;
    *(uint32_t*)(cave + n) = offsets[i]; n += 4;
    *(uint32_t*)(cave + n) = 0; n += 4;
  }
  cave[n++] = 0x48; cave[n++] = 0x8b; cave[n++] = 0x91;
  *(uint32_t*)(cave + n) = 0x90; n += 4;
  cave[n++] = 0xe9;
  *(int32_t*)(cave + n) = (int32_t)((site + 7) - (cave + n + 4)); n += 4;
  DWORD old;
  if (!VirtualProtect(site, 7, PAGE_EXECUTE_READWRITE, &old)) return 4;
  site[0] = 0xe9;
  *(int32_t*)(site + 1) = (int32_t)(cave - (site + 5));
  site[5] = 0x90; site[6] = 0x90;
  VirtualProtect(site, 7, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 7);
  log_line("destructor: forgets the vector at %p (cave %p)", (void*)site, (void*)cave);
  return 0;
}

/* ---- probe: what the Cup menu's draw builder reads from the world ---- */
#define OWNER_RVA      0x3705e10
#define PHKIND_RVA     0x150af30
#define DRAW_RVA       0xb31840
#define ENTRANTS_RVA   0xb2ecc0
#define ROWINFO_RVA    0xb1cda0
#define POST_RVA       0xb31330
#define DECIDE_RVA     0xb302b0
#define CONFIRM_RVA    0xb30610
#define TSC_DECIDE_RVA 0xc95a10
#define TSC_INIT_RVA   0xc95420
#define TSC_INSERT_RVA 0xc934f0
#define CUPSEL_DECIDE_RVA 0xc6bdd0
#define CUPSEL_RULES_RVA 0xb1cf00

typedef uint16_t (*phkind_fn2)(int*, int);
typedef void (*probe_fn)(void*, uint64_t);

static volatile uint64_t g_hook_ret;
static volatile uint64_t g_hook_stack;
static cup_init_fn g_group_init;

static void probe_state(const char* where, void* self, uint64_t flag)
{
  uint64_t owner = *(uint64_t*)(g_base + OWNER_RVA);
  uint64_t block = 0;
  uint32_t count = 0, comp = 0;
  uint16_t g2 = 0xffff, k3 = 0xffff;
  if (owner && readable((void*)(owner + 0x48), 8)) block = *(uint64_t*)(owner + 0x48);
  /* fl26caps moves the regulation array and its count; the live displacement of the
     patched count load at 0x140a9b35f is the offset the engine itself uses. */
  if (block && readable((void*)(g_base + 0xa9b35f), 7)) {
    int32_t moved = *(int32_t*)(g_base + 0xa9b35f + 3);
    if (moved > 0 && readable((void*)(block + (uint32_t)moved), 4))
      count = *(uint32_t*)(block + (uint32_t)moved);
  }
  if (block && readable((void*)(block + 0xd0bcf4), 4)) {
    if (!count && readable((void*)(block + 0xd0bcf4), 4)) count = *(uint32_t*)(block + 0xd0bcf4);
    if (readable((void*)(block + 0x1787b5c), 4)) comp = *(uint32_t*)(block + 0x1787b5c);
    if (readable((void*)(block + 0xc12e9c), 0x314)) {
      phkind_fn2 pk = (phkind_fn2)(g_base + PHKIND_RVA);
      g2 = pk((int*)&comp, 2);
      k3 = pk((int*)&comp, 3);
    }
  }
  uint32_t e0 = 0, e4 = 0, cid = 0xffffffff, g2b = 0xffff, k3b = 0xffff;
  uint64_t gb = 0, ge = 0, pb = 0, pe = 0;
  if (readable((char*)self + 0xe0, 0x0c)) {
    e0 = *(uint32_t*)((char*)self + 0xe0);
    e4 = *(uint32_t*)((char*)self + 0xe4);
  }
  if (readable((char*)self + 0xc4, 4)) {
    cid = *(uint32_t*)((char*)self + 0xc4);
    uint32_t key = cid;
    if (block && readable((void*)(block + 0xc12e9c), 0x314)) {
      phkind_fn2 pk = (phkind_fn2)(g_base + PHKIND_RVA);
      g2b = pk((int*)&key, 2);
      k3b = pk((int*)&key, 3);
    }
  }
  if (readable((char*)self + 0x90, 0x10)) {
    gb = *(uint64_t*)((char*)self + 0x90);
    ge = *(uint64_t*)((char*)self + 0x98);
  }
  if (readable((char*)self + 0xa8, 0x10)) {
    pb = *(uint64_t*)((char*)self + 0xa8);
    pe = *(uint64_t*)((char*)self + 0xb0);
  }
  log_line("probe %s: self=%p flag=%llu owner=%p block=%p count=%u comp=%u g2=%u k3=%u cid=%u g2b=%u k3b=%u groups=%lld phases=%lld e0=%u e4=%u c0=%02x d8=%02x d9=%02x",
           where, self, (unsigned long long)flag, (void*)owner, (void*)block, count, comp,
           (unsigned)g2, (unsigned)k3, cid, (unsigned)g2b, (unsigned)k3b,
           (long long)((ge - gb) / 0x20), (long long)((pe - pb) / 0x18), e0, e4,
           readable((char*)self + 0xc0, 1) ? *(unsigned char*)((char*)self + 0xc0) : 0xff,
           readable((char*)self + 0xd8, 1) ? *(unsigned char*)((char*)self + 0xd8) : 0xff,
           readable((char*)self + 0xd9, 1) ? *(unsigned char*)((char*)self + 0xd9) : 0xff);
  if (block && readable((void*)(block + 0xc12e9c), 0x314)) {
    phkind_fn2 pk = (phkind_fn2)(g_base + PHKIND_RVA);
    typedef uint16_t* (*reg_fn)(uint64_t, uint16_t);
    reg_fn rf = (reg_fn)(g_base + 0x14bb000);
    uint32_t key = cid;
    uint16_t kinds[2];
    kinds[0] = pk((int*)&key, 2);
    kinds[1] = pk((int*)&key, 3);
    for (int i = 0; i < 2; i++) {
      if (kinds[i] == 0xffff) continue;
      uint16_t* rec = rf(block, kinds[i]);
      if (readable(rec, 0x310))
        log_line("probe reg %u: teams=%u flags=%08x type=%u parent=%u",
                 (unsigned)kinds[i], (unsigned)(rec[0x186] & 0x7f),
                 *(uint32_t*)((char*)rec + 0x184), *(uint32_t*)((char*)rec + 0x84),
                 (unsigned)rec[0x3b]);
    }
  }
}

static void probe_draw(void* self, uint64_t flag)
{
  probe_state("draw", self, flag);
}

static void probe_entrants(void* self, uint64_t flag)
{
  probe_state("entrants", self, flag);
}

static void probe_post(void* self, uint64_t flag)
{
  probe_state("post", self, flag);
}

static void probe_decide(void* self, uint64_t flag)
{
  probe_state("decide", self, flag);
}

static void probe_team_row(void* self, uint64_t row_arg)
{
  (void)self;
  if (!g_team_count) return;
  unsigned char* row = (unsigned char*)(uintptr_t)row_arg;
  if (!row || !readable(row + 8, 0x18)) return;
  unsigned char* begin = *(unsigned char**)(row + 8);
  unsigned char* end = *(unsigned char**)(row + 0x10);
  if (!begin || !end || end < begin || (size_t)(end - begin) % 0x50) return;
  size_t n = (size_t)(end - begin) / 0x50, kept = 0;
  static int logged = 0;
  if (logged < 6 && n) {
    logged++;
    log_line("teams: row %u club(s), first ids %u/%u %u/%u %u/%u",
             (unsigned)n, *(uint32_t*)begin, *(uint32_t*)(begin + 4),
             n > 1 ? *(uint32_t*)(begin + 0x50) : 0, n > 1 ? *(uint32_t*)(begin + 0x54) : 0,
             n > 2 ? *(uint32_t*)(begin + 0xa0) : 0, n > 2 ? *(uint32_t*)(begin + 0xa4) : 0);
  }
  for (size_t i = 0; i < n; i++) {
    unsigned char* entry = begin + i * 0x50;
    uint32_t id = *(uint32_t*)entry;
    int ok = 0;
    for (size_t k = 0; k < g_team_count; k++) if (g_teams[k] == id) { ok = 1; break; }
    if (!ok) continue;
    if (kept != i) memmove(begin + kept * 0x50, entry, 0x50);
    kept++;
  }
  if (kept == n) return;
  *(unsigned char**)(row + 0x10) = begin + kept * 0x50;
  log_line("teams: row keeps %u of %u club(s)", (unsigned)kept, (unsigned)n);
}

static void probe_tsc_init(void* self, uint64_t flag)
{
  (void)flag;
  uint64_t ret = g_hook_ret;
  uint64_t stack = g_hook_stack;
  char chain[256]; size_t q = 0;
  int shown = 0;
  for (int i = 1; i < 48 && shown < 8 && stack; i++) {
    uint64_t v = 0;
    if (!readable((void*)(stack + i * 8), 8)) break;
    v = *(uint64_t*)(stack + i * 8);
    if (v >= 0x140001000ULL && v < 0x142000000ULL) {
      q += (size_t)snprintf(chain + q, sizeof chain - q, " %llx", (unsigned long long)(v - g_base));
      shown++;
    }
  }
  log_line("probe tscinit: self=%p ret=%llx chain:%s",
           self, (unsigned long long)(ret ? ret - g_base : 0), chain);
}

static void probe_cupsel_rules(void* self, uint64_t index)
{
  g_selected_menu = NULL;
  g_selected_index = g_selected_cid = UINT32_MAX;
  if (!readable(self, 0xd0)) return;
  const cup_vector* rows = (const cup_vector*)((char*)self + 0x90);
  const cup_vector* rules = (const cup_vector*)((char*)self + 0xb8);
  size_t count, capacity, rule_count;
  if (!vector_size(rows, &count, &capacity) ||
      !vector_size(rules, &rule_count, &capacity) || index >= count || index >= rule_count)
    return;
  uint32_t cid = rows->begin[index].cid;
  uint32_t rule_cid = rules->begin[index].cid;
  if (cid != rule_cid) {
    static int logged = 0;
    if (logged < 6) {
      logged++;
      log_line("rules: misaligned index=%u cid=%u rule_cid=%u", (unsigned)index, cid, rule_cid);
    }
    return;
  }
  g_selected_menu = self;
  g_selected_index = (uint32_t)index;
  g_selected_cid = cid;
  log_line("rules: self=%p index=%u cid=%u reg=%u", self, g_selected_index, cid,
           (unsigned)rows->begin[index].reg);
  /* What the phase resolver answers for a native cup and for ours, with the world loaded:
     0x14150af30 takes a pointer to the cid and a role (2 groups, 3 knockout). */
  phkind_fn2 pk = (phkind_fn2)(g_base + PHKIND_RVA);
  int native = 8, mine = 3035;
  log_line("phkind: cid 8 g2=%u k3=%u | cid 3035 g2=%u k3=%u",
           (unsigned)pk(&native, 2), (unsigned)pk(&native, 3),
           (unsigned)pk(&mine, 2), (unsigned)pk(&mine, 3));
}

static void probe_cupsel_decide(void* self, uint64_t flag)
{
  (void)flag;
  g_pending_cid = UINT32_MAX;
  if (self != g_selected_menu || !readable(self, 0xa8)) return;
  const cup_vector* rows = (const cup_vector*)((char*)self + 0x90);
  size_t count, capacity;
  if (!vector_size(rows, &count, &capacity) || g_selected_index >= count ||
      rows->begin[g_selected_index].cid != g_selected_cid) return;
  int index = ((int (*)(void*))(g_base + 0xe3d140))(self);
  if (index < 0 || (uint32_t)index != g_selected_index) {
    log_line("cupsel-decide: stale rules index=%u native=%d", g_selected_index, index);
    return;
  }
  if (g_selected_cid >= 1000 && g_selected_cid < MAX_CUPS)
    g_pending_cid = g_selected_cid;
  log_line("cupsel-decide: index=%u cid=%u pending=%u", g_selected_index,
           g_selected_cid, g_pending_cid);
}

static void probe_tsc(void* self, uint64_t flag)
{
  uint64_t ret = g_hook_ret;
  uint64_t stack = g_hook_stack;
  char chain[256]; size_t q = 0;
  int shown = 0;
  for (int i = 1; i < 48 && shown < 8 && stack; i++) {
    uint64_t v = 0;
    if (!readable((void*)(stack + i * 8), 8)) break;
    v = *(uint64_t*)(stack + i * 8);
    if (v >= 0x140001000ULL && v < 0x142000000ULL) {
      q += (size_t)snprintf(chain + q, sizeof chain - q, " %llx", (unsigned long long)(v - g_base));
      shown++;
    }
  }
  log_line("probe tsc: self=%p flag=%llu ret=%llx stack=%p chain:%s",
           self, (unsigned long long)flag, (unsigned long long)(ret ? ret - g_base : 0),
           (void*)stack, chain);
}

static volatile LONG g_page_logs;

/* 0x141fa0f90: the competition page's sub-page dispatcher.  It takes the page object in rcx,
   reads its request at [self+0x78] and switches on the id at +0x54 (16 cases).  Logging that
   id shows which sub-page a competition asks for: the group page is the one that never comes
   for the added cups.  The prologue is mov rax,rsp; push rdi (4 whole bytes). */
static void probe_page(void* selfp, uint64_t unused)
{
  (void)unused;
  uintptr_t self = (uintptr_t)selfp;
  if (g_page_logs >= 2000) return;
  if (!readable((void*)self, 0x80)) return;
  uintptr_t req = *(uintptr_t*)(self + 0x78);
  uint32_t id = 0xffffffffu, ready = 0xffffffffu;
  if (req && readable((void*)req, 0x58)) {
    id = *(uint32_t*)(req + 0x54);
    ready = *(uint32_t*)(req + 0x50);
  }
  uintptr_t vt = *(uintptr_t*)self;
  if (id == 10 || id == 13) return;   /* the team selector's own pages: noise */
  InterlockedIncrement(&g_page_logs);
  log_line("page: self=%p vt=%llx req=%p id=%u ready=%08x ret=%llx", (void*)self,
           (unsigned long long)(vt >= g_base ? vt - g_base : vt), (void*)req, id, ready,
           (unsigned long long)(g_hook_ret >= g_base ? g_hook_ret - g_base : g_hook_ret));
}

static char group_init_handler(void* self, uint64_t a, uint64_t b, uint64_t c)
{
  char result = g_group_init(self, a, b, c);
  if (result && readable(self, 0xc8)) {
    uint32_t cid = *(uint32_t*)((char*)self + 0xc4);
    if (cid == g_pending_cid) {
      g_pending_cid = UINT32_MAX;
      uintptr_t gb = *(uintptr_t*)((char*)self + 0x90);
      uintptr_t ge = *(uintptr_t*)((char*)self + 0x98);
      uintptr_t pb = *(uintptr_t*)((char*)self + 0xa8);
      uintptr_t pe = *(uintptr_t*)((char*)self + 0xb0);
      if (gb == ge) {
        if (pb == pe) ((void (*)(void*))(g_base + 0xb2eee0))(self);
        ((void (*)(void*))(g_base + 0xb309b0))(self);
      }
      probe_state("requested-draw", self, 0);
    }
  }
  return result;
}

/* Enter a probe function with the hook's two arguments, keep every register the original
   bytes expect, then run those bytes and return to the next instruction. */
static int probe_hook(uintptr_t rva, int copy, const unsigned char* expected, probe_fn fn, const char* name)
{
  unsigned char* site = (unsigned char*)(g_base + rva);
  uintptr_t chain_target = 0;
  if (!readable(site, copy)) return -1;
  if (memcmp(site, expected, (size_t)copy)) {
    if (site[0] == 0xe9) {
      int32_t rel = 0;
      memcpy(&rel, site + 1, sizeof rel);
      chain_target = (uintptr_t)(site + 5 + rel);
      log_line("probe: %s chaining after %p", name, (void*)chain_target);
    } else {
      char seen[64]; size_t q = 0;
      for (int i = 0; i < copy && q + 3 < sizeof seen; i++)
        q += (size_t)snprintf(seen + q, sizeof seen - q, "%02x", site[i]);
      log_line("probe: %s refused -- site has %s", name, seen);
      return -4;
    }
  }
  unsigned char* cave = NULL;
  for (uintptr_t off = 0x20000000; off < 0x70000000; off += 0x04000000) {
    cave = VirtualAlloc((void*)(g_base + off), 512, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (cave) break;
  }
  if (!cave) return -2;
  size_t n = 0;
  static const unsigned char pushes[] = { 0x9c,0x50,0x51,0x52,0x41,0x50,0x41,0x51,0x41,0x52,0x41,0x53 };
  memcpy(cave + n, pushes, sizeof pushes); n += sizeof pushes;
  cave[n++] = 0x48; cave[n++] = 0x8d; cave[n++] = 0x44; cave[n++] = 0x24; cave[n++] = 0x40;
  cave[n++] = 0x48; cave[n++] = 0xa3;
  *(uint64_t*)(cave + n) = (uint64_t)(uintptr_t)&g_hook_stack; n += 8;
  cave[n++] = 0x48; cave[n++] = 0x8b; cave[n++] = 0x44; cave[n++] = 0x24; cave[n++] = 0x40;
  cave[n++] = 0x48; cave[n++] = 0xa3;
  *(uint64_t*)(cave + n) = (uint64_t)(uintptr_t)&g_hook_ret; n += 8;
  cave[n++] = 0x48; cave[n++] = 0x81; cave[n++] = 0xec;
  *(uint32_t*)(cave + n) = 0x88; n += 4;
  for (int i = 0; i < 6; i++) {
    cave[n++] = 0xf3; cave[n++] = 0x0f; cave[n++] = 0x7f;
    cave[n++] = (unsigned char)(0x44 + i * 8); cave[n++] = 0x24;
    cave[n++] = (unsigned char)(0x20 + i * 16);
  }
  cave[n++] = 0x48; cave[n++] = 0xb8;
  *(uint64_t*)(cave + n) = (uint64_t)(uintptr_t)fn; n += 8;
  cave[n++] = 0xff; cave[n++] = 0xd0;
  for (int i = 0; i < 6; i++) {
    cave[n++] = 0xf3; cave[n++] = 0x0f; cave[n++] = 0x6f;
    cave[n++] = (unsigned char)(0x44 + i * 8); cave[n++] = 0x24;
    cave[n++] = (unsigned char)(0x20 + i * 16);
  }
  cave[n++] = 0x48; cave[n++] = 0x81; cave[n++] = 0xc4;
  *(uint32_t*)(cave + n) = 0x88; n += 4;
  static const unsigned char pops[] = { 0x41,0x5b,0x41,0x5a,0x41,0x59,0x41,0x58,0x5a,0x59,0x58,0x9d };
  memcpy(cave + n, pops, sizeof pops); n += sizeof pops;
  if (chain_target) {
    cave[n++] = 0xff; cave[n++] = 0x25;
    *(uint32_t*)(cave + n) = 0; n += 4;
    *(uint64_t*)(cave + n) = (uint64_t)chain_target; n += 8;
  } else {
    memcpy(cave + n, site, (size_t)copy); n += (size_t)copy;
    cave[n++] = 0xe9;
    *(int32_t*)(cave + n) = (int32_t)((site + copy) - (cave + n + 4)); n += 4;
  }
  DWORD old;
  if (!VirtualProtect(site, (SIZE_T)copy, PAGE_EXECUTE_READWRITE, &old)) return -3;
  site[0] = 0xe9;
  *(int32_t*)(site + 1) = (int32_t)(cave - (site + 5));
  for (int i = 5; i < copy; i++) site[i] = 0x90;
  VirtualProtect(site, (SIZE_T)copy, old, &old);
  FlushInstructionCache(GetCurrentProcess(), cave, n);
  FlushInstructionCache(GetCurrentProcess(), site, (SIZE_T)copy);
  log_line("probe: %s at %p (cave %p, %d bytes)", name, (void*)site, (void*)cave, copy);
  return 0;
}

static int hook_group_init(void)
{
  const uintptr_t slots[] = { 0x269a620, 0x27226f8, 0x2722988, 0x27298e0 };
  g_group_init = (cup_init_fn)(g_base + CONFIRM_RVA);
  for (size_t i = 0; i < sizeof slots / sizeof slots[0]; i++) {
    uintptr_t* slot = (uintptr_t*)(g_base + slots[i]);
    if (!readable(slot, sizeof *slot) || *slot != (uintptr_t)g_group_init) return 1;
  }
  for (size_t i = 0; i < sizeof slots / sizeof slots[0]; i++) {
    uintptr_t* slot = (uintptr_t*)(g_base + slots[i]);
    DWORD old;
    if (!VirtualProtect(slot, sizeof *slot, PAGE_READWRITE, &old)) return 2;
    *slot = (uintptr_t)group_init_handler;
    VirtualProtect(slot, sizeof *slot, old, &old);
  }
  log_line("groups: init wrapper installed on 4 native vtables");
  return 0;
}

__declspec(dllexport) int fl26_cup_install(void)
{
  if (g_installed) return 0;
  if (!g_count) return 1;
  static const unsigned char init[] = {
    0x40,0x53,0x48,0x83,0xec,0x20,0x48,0x8b,0xd9,0xe8,0xb2,0xf1,0x14,0x00 };
  g_base = (uintptr_t)GetModuleHandleW(NULL);
  if (!matches(CUPSEL_INIT_RVA, init, sizeof init)) {
    log_line("install: signature mismatch");
    return 2;
  }
  uintptr_t* slot = (uintptr_t*)(g_base + CUPSEL_VT_RVA);
  if (!readable(slot, sizeof *slot)) return 3;
  uintptr_t previous = *slot;
  if (previous != g_base + CUPSEL_INIT_RVA) {
    MEMORY_BASIC_INFORMATION info;
    HMODULE swiss = GetModuleHandleW(L"fl26swiss.dll");
    if (!swiss || !VirtualQuery((void*)previous, &info, sizeof info) ||
        info.AllocationBase != swiss) {
      log_line("install: unrecognised CupSelect owner %p", (void*)previous);
      return 4;
    }
  }
  g_init = (cup_init_fn)(g_base + CUPSEL_INIT_RVA);
  int dtor = patch_destructor();
  if (dtor) {
    log_line("install: destructor patch refused (%d)", dtor);
    return 6;
  }
  DWORD old;
  if (!VirtualProtect(slot, sizeof *slot, PAGE_READWRITE, &old)) return 5;
  *slot = (uintptr_t)cup_handler;
  VirtualProtect(slot, sizeof *slot, old, &old);
  g_installed = 1;
  log_line("install: FL27 CupSelect %p -> %p; all cups, native init, pool=2",
           (void*)previous, (void*)cup_handler);
  static const unsigned char draw_head[6] = { 0x48,0x89,0x4c,0x24,0x08,0x55 };
  static const unsigned char entrants_head[6] = { 0x40,0x57,0x48,0x83,0xec,0x60 };
  probe_hook(DRAW_RVA, 6, draw_head, probe_draw, "draw");
  probe_hook(ENTRANTS_RVA, 6, entrants_head, probe_entrants, "entrants");
  static const unsigned char post_head[8] = { 0x40,0x57,0x41,0x56,0x48,0x83,0xec,0x38 };
  probe_hook(POST_RVA, 8, post_head, probe_post, "post");
  static const unsigned char decide_head[5] = { 0x48,0x89,0x5c,0x24,0x08 };
  probe_hook(DECIDE_RVA, 5, decide_head, probe_decide, "decide");
  if (hook_group_init()) return 7;
  /* mov rax,rsp; push rdi; sub rsp,0x130 -- 11 whole bytes: the cave must run whole
     instructions and skip the 5-byte jump it patches at the entry. */
  static const unsigned char page_head[11] = { 0x48,0x8b,0xc4,0x57,0x48,0x81,0xec,0x30,0x01,0x00,0x00 };
  probe_hook(0x1fa0f90, 11, page_head, probe_page, "page");
  static const unsigned char tsc_head[6] = { 0x40,0x57,0x48,0x83,0xec,0x40 };
  probe_hook(TSC_DECIDE_RVA, 6, tsc_head, probe_tsc, "tsc");
  static const unsigned char tscinit_head[10] = { 0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10 };
  probe_hook(TSC_INIT_RVA, 10, tscinit_head, probe_tsc_init, "tscinit");
  static const unsigned char insert_head[6] = { 0x40,0x55,0x56,0x57,0x41,0x54 };
  probe_hook(TSC_INSERT_RVA, 6, insert_head, probe_team_row, "insert");
  static const unsigned char cupsel_decide_head[6] = { 0x40,0x57,0x48,0x83,0xec,0x20 };
  probe_hook(CUPSEL_DECIDE_RVA, 6, cupsel_decide_head, probe_cupsel_decide, "cupsel-decide");
  static const unsigned char rules_head[6] = { 0x40,0x55,0x56,0x57,0x41,0x56 };
  probe_hook(CUPSEL_RULES_RVA, 6, rules_head, probe_cupsel_rules, "rules");
  return 0;
}

__declspec(dllexport) int fl26_cup_boot(void)
{
  int count = load_catalog();
  if (count <= 0) return count ? count : -10;
  return fl26_cup_install();
}

BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID reserved)
{
  (void)reserved;
  if (reason == DLL_PROCESS_ATTACH) {
    DisableThreadLibraryCalls(module);
    if (GetModuleFileNameA(module, g_log_path, MAX_PATH)) {
      strcpy(g_catalog_path, g_log_path);
      char* slash = strrchr(g_catalog_path, '\\');
      if (slash) strcpy(slash + 1, "fl26cups.txt");
      char* dot = strrchr(g_log_path, '.');
      if (dot) strcpy(dot, ".log");
    }
  }
  return TRUE;
}
