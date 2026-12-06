import ctypes, ctypes.wintypes as w, struct, subprocess, sys

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k32.OpenProcess.restype = w.HANDLE
k32.ReadProcessMemory.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
k32.ReadProcessMemory.restype = w.BOOL
k32.WriteProcessMemory.argtypes = [
    w.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
k32.WriteProcessMemory.restype = w.BOOL
out = subprocess.run(
    ["powershell", "-NoProfile", "-Command", "(Get-Process FL_2027).Id"],
    capture_output=True,
    text=True,
).stdout.strip()
if not out:
    print("NOT_READY no process")
    sys.exit(2)
pid = int(out)
h = k32.OpenProcess(0x438, False, pid)
if not h:
    print("NOT_READY no handle")
    sys.exit(2)


def rd(a, n):
    b = ctypes.create_string_buffer(n)
    g = ctypes.c_size_t()
    if (
        not k32.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(g))
        or g.value != n
    ):
        return None
    return b.raw


def wr(a, data):
    g = ctypes.c_size_t()
    buf = ctypes.create_string_buffer(data, len(data))
    return bool(
        k32.WriteProcessMemory(h, ctypes.c_void_p(a), buf, len(data), ctypes.byref(g))
    ) and g.value == len(data)


def u64(a):
    b = rd(a, 8)
    return None if b is None else struct.unpack("<Q", b)[0]


owner = u64(0x143705E10)
block = u64(owner + 0x48) if owner else None
if not block:
    print("NOT_READY owner/block not set yet", owner)
    sys.exit(2)
cb = rd(block + 0x71F5F2B8, 4)
if not cb:
    print("NOT_READY count unreadable")
    sys.exit(2)
count = struct.unpack("<I", cb)[0]
found = []
for i in range(count):
    off = block + 0x5B6D0BF0 + i * 0x314
    b = rd(off, 0x188)
    if not b or len(b) < 0x188:
        break
    if struct.unpack_from("<I", b, 0x80)[0] != 3035:
        continue
    found.append((i, off, b))
print("pid", pid, "count", count, "records", len(found))
if not found:
    print("NOT_READY")
    sys.exit(2)
for i, off, b in found:
    rid = struct.unpack_from("<H", b, 0)[0]
    flags = struct.unpack_from("<I", b, 0x184)[0]
    new = flags & 0x3FFFFFFF
    ok = wr(off + 0x184, struct.pack("<I", new))
    after = struct.unpack("<I", rd(off + 0x184, 4))[0]
    print(
        "id",
        rid,
        "flags",
        hex(flags),
        "->",
        hex(after),
        "ok" if ok and after == new else "FAIL",
    )
print("DONE")
