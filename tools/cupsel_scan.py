"""cupsel_scan.py -- locate the Cup menu's row vector by its 3035 row and dump it.

A row is 12 bytes: u32 competition id, u16 regulation id, six bytes the game keeps
(append_cups copies them from the first native row).  The vector is found by the id of
the cup we appended: around it the rows must be 3035 followed by other plausible ids at
a twelve byte stride.
"""

import argparse
import ctypes
import struct
import sys

sys.path.insert(0, "tools")
from cup_season_probe import configure_api
from livedump import Mem, find_pid, k32

MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_GUARD = 0x100
PAGE_NOACCESS = 0x01


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", ctypes.c_ulong),
        ("RegionSize", ctypes.c_size_t),
        ("State", ctypes.c_ulong),
        ("Protect", ctypes.c_ulong),
        ("Type", ctypes.c_ulong),
    ]


k32.VirtualQueryEx.argtypes = [
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.POINTER(MBI),
    ctypes.c_size_t,
]
k32.VirtualQueryEx.restype = ctypes.c_size_t

NEEDLE = struct.pack("<IH", 3035, 4798)


def plausible(data, off, rows):
    for i in range(rows):
        pass
    for i in range(rows):
        cid, reg = struct.unpack_from("<IH", data, off + i * 12)
        if not (1 <= cid <= 4095) or reg > 65534:
            return False
    ids = [struct.unpack_from("<I", data, off + i * 12)[0] for i in range(rows)]
    return all(ids[i] <= ids[i + 1] for i in range(rows - 1))


def scan(mem):
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFFF0000:
        if not k32.VirtualQueryEx(
            mem.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)
        ):
            break
        base = mbi.BaseAddress or 0
        size = mbi.RegionSize or 0
        if (
            mbi.State == MEM_COMMIT
            and mbi.Type == MEM_PRIVATE
            and not (mbi.Protect & (PAGE_GUARD | PAGE_NOACCESS))
            and 0x1000 <= size <= 0x4000000
        ):
            data = mem.read(base, size)
            if data:
                pos = data.find(NEEDLE)
                while pos >= 0:
                    for start in range(pos - 7 * 12, pos + 1, 4):
                        if start < 0 or start + 200 * 12 > len(data):
                            continue
                        if plausible(data, start, 12):
                            return base + start, data, start
                    pos = data.find(NEEDLE, pos + 1)
        addr = base + max(size, 0x1000)
    return 0, None, 0


def dump(data, off, rows):
    for i in range(rows):
        o = off + i * 12
        if o + 12 > len(data):
            break
        cid, reg = struct.unpack_from("<IH", data, o)
        print(
            "%3d cid=%-5d reg=%-6d rest=%s" % (i, cid, reg, data[o + 6 : o + 12].hex())
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=40)
    args = ap.parse_args()
    configure_api()
    pid = find_pid(b"FL_2027.exe")
    if not pid:
        raise SystemExit("FL_2027.exe is not running")
    mem = Mem(pid[0])
    try:
        at, data, off = scan(mem)
        print("vector at", hex(at) if at else "not found")
        if not at:
            return
        first = max(off - 8 * 12, 0)
        dump(data, first, args.rows)
    finally:
        mem.close()


if __name__ == "__main__":
    main()
