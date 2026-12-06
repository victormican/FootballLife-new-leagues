local m = {}
local dll_log, logbuf

local function drain()
  if not dll_log then return end
  local n = tonumber(dll_log(logbuf, 4096))
  if n > 0 then
    for line in ffi.string(logbuf, n):gmatch("[^\n]+") do log("fl26cup: " .. line) end
  end
end

function m.init(ctx)
  if not ffi then log("fl26cup: requires luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void* fl26cup_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int fl26cup_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    void* fl26cup_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
    typedef int (*fl26cup_configure_fn)(const uint16_t*, const uint16_t*, int);
    typedef int (*fl26cup_install_fn)(void);
    typedef int (*fl26cup_log_fn)(char*, int);
  ]])
  local sep = string.char(92)
  local root = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep
  local file = io.open(root .. "fl26cups.txt", "r")
  if not file then log("fl26cup: no fl26cups.txt catalog"); return end
  local ids, regs, bad = {}, {}, nil
  for line in file:lines() do
    local cid, reg = line:match("^%s*cup%s+(%d+)%s+(%d+)")
    if cid then
      cid, reg = tonumber(cid), tonumber(reg)
      if cid < 1 or cid > 4095 or reg > 65534 or #ids >= 4096 then
        bad = line
        break
      end
      ids[#ids + 1] = cid
      regs[#regs + 1] = reg
    end
  end
  file:close()
  if bad then log("fl26cup: catalog row rejected: " .. bad); return end
  if #ids == 0 then log("fl26cup: empty catalog"); return end
  local path = root .. "fl26cup.dll"
  local n = ffi.C.fl26cup_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n <= 0 then log("fl26cup: invalid DLL path"); return end
  local wide = ffi.new("uint16_t[?]", n)
  ffi.C.fl26cup_MultiByteToWideChar(65001, 0, path, -1, wide, n)
  local handle = ffi.C.fl26cup_LoadLibraryW(wide)
  if handle == nil then log("fl26cup: LoadLibraryW failed"); return end
  local configure = ffi.C.fl26cup_GetProcAddress(handle, "fl26_cup_configure")
  local install = ffi.C.fl26cup_GetProcAddress(handle, "fl26_cup_install")
  local logger = ffi.C.fl26cup_GetProcAddress(handle, "fl26_cup_log")
  if configure == nil or install == nil or logger == nil then
    log("fl26cup: missing exports"); return
  end
  dll_log = ffi.cast("fl26cup_log_fn", logger)
  logbuf = ffi.new("char[4096]")
  local buffer = ffi.new("uint16_t[?]", #ids)
  local rules = ffi.new("uint16_t[?]", #regs)
  for i = 1, #ids do buffer[i - 1] = ids[i]; rules[i - 1] = regs[i] end
  local count = tonumber(ffi.cast("fl26cup_configure_fn", configure)(buffer, rules, #ids))
  if count < 0 then log("fl26cup: rejected catalog " .. count); drain(); return end
  local status = tonumber(ffi.cast("fl26cup_install_fn", install)())
  log(string.format("fl26cup: %d cups, install status=%d", count, status))
  drain()
  ctx.register("livecpk_make_key", m.make_key)
  ctx.register("key_down", m.key_down)
end

function m.make_key(ctx, filename)
  drain()
  return nil
end

function m.key_down(ctx, vkey)
  drain()
end

return m
