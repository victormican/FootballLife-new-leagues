#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>

#define MAX_CUPS 4096
#define CUPSEL_VT_RVA 0x2692d18
#define CUPSEL_INIT_RVA 0xb1c990
#define POOL_ALLOC_RVA 0x3fb330
#define POOL_FREE_RVA 0x3fb5b0

typedef struct { uint32_t cid; uint16_t reg; unsigned char rest[6]; } cup_item;
typedef struct { cup_item *begin, *end, *cap; } cup_vector;
typedef char (*cup_init_fn)(void*, uint64_t, uint64_t, uint64_t);
typedef void* (*pool_alloc_fn)(int*, size_t, size_t, size_t);
typedef void (*pool_free_fn)(int*, void*);

static uintptr_t g_base;
static cup_init_fn g_init;
static pool_alloc_fn g_alloc;
static pool_free_fn g_free;
static uint16_t g_cids[MAX_CUPS];
static uint16_t g_regs[MAX_CUPS];
static size_t g_count;
static char g_log_path[MAX_PATH];
static char g_log[65536];
static size_t g_log_len;
static int g_installed;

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
    int pool = 2;
    size_t wanted = size + missing;
    cup_item* bigger = g_alloc(&pool, wanted * sizeof(cup_item), 0x10, 0x10);
    if (!bigger) return -3;
    if (size) memcpy(bigger, v->begin, size * sizeof(cup_item));
    cup_item* old = v->begin;
    v->begin = bigger;
    v->end = bigger + size;
    v->cap = bigger + wanted;
    if (old) g_free(&pool, old);
    log_line("grow: %u -> %u slots, pool=2", (unsigned)capacity, (unsigned)wanted);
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

static char cup_handler(void* self, uint64_t a, uint64_t b, uint64_t c)
{
  log_line("enter: self=%p", self);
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

__declspec(dllexport) int fl26_cup_install(void)
{
  if (g_installed) return 0;
  if (!g_count) return 1;
  static const unsigned char init[] = {
    0x40,0x53,0x48,0x83,0xec,0x20,0x48,0x8b,0xd9,0xe8,0xb2,0xf1,0x14,0x00 };
  static const unsigned char alloc[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x57,0x41,0x56,0x41,0x57 };
  static const unsigned char release[] = {
    0x44,0x8b,0x01,0x33,0xc0,0x45,0x85,0xc0,0x74,0x17 };
  static const unsigned char destructor[] = {
    0x48,0x8b,0x91,0x90,0x00,0x00,0x00,0x48,0x85,0xd2,0x74,0x2a,
    0xc7,0x44,0x24,0x40,0x02,0x00,0x00,0x00,0x48,0x8d,0x4c,0x24,0x40,
    0xe8,0x8b,0x03,0x79,0xff };
  g_base = (uintptr_t)GetModuleHandleW(NULL);
  if (!matches(CUPSEL_INIT_RVA, init, sizeof init) ||
      !matches(POOL_ALLOC_RVA, alloc, sizeof alloc) ||
      !matches(POOL_FREE_RVA, release, sizeof release) ||
      !matches(0xc6b207, destructor, sizeof destructor)) {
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
  g_alloc = (pool_alloc_fn)(g_base + POOL_ALLOC_RVA);
  g_free = (pool_free_fn)(g_base + POOL_FREE_RVA);
  DWORD old;
  if (!VirtualProtect(slot, sizeof *slot, PAGE_READWRITE, &old)) return 5;
  *slot = (uintptr_t)cup_handler;
  VirtualProtect(slot, sizeof *slot, old, &old);
  g_installed = 1;
  log_line("install: FL27 CupSelect %p -> %p; all cups, native init, pool=2",
           (void*)previous, (void*)cup_handler);
  return 0;
}

BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID reserved)
{
  (void)reserved;
  if (reason == DLL_PROCESS_ATTACH) {
    DisableThreadLibraryCalls(module);
    if (GetModuleFileNameA(module, g_log_path, MAX_PATH)) {
      char* dot = strrchr(g_log_path, '.');
      if (dot) strcpy(dot, ".log");
    }
  }
  return TRUE;
}