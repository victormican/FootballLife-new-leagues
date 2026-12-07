"""Read the live Cup/League standings pool using the engine's patched layout."""

import argparse
import ctypes
import ctypes.wintypes as w
import hashlib
import json
import struct
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from livedump import Mem, find_pid, k32


BASE = 0x140000000
STRIDE = 0xB4
TABLE_STRIDE = 0x187C


def configure_api():
    k32.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    k32.CreateToolhelp32Snapshot.restype = w.HANDLE
    k32.Process32First.argtypes = [w.HANDLE, ctypes.c_void_p]
    k32.Process32Next.argtypes = [w.HANDLE, ctypes.c_void_p]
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
    k32.CloseHandle.argtypes = [w.HANDLE]


def read_required(mem, address, size):
    data = mem.read(address, size)
    if data is None:
        raise OSError(f"Cannot read {size:#x} bytes at {address:#x}")
    return data


def read_immediate(mem, rva, prefix):
    data = read_required(mem, BASE + rva, len(prefix) + 4)
    if not data.startswith(prefix):
        raise ValueError(f"Unsupported instruction at {BASE + rva:#x}: {data.hex()}")
    return struct.unpack_from("<I", data, len(prefix))[0]


def parse_header(data, table_count, sentinel):
    entries = []
    keys = Counter()
    for index in range(len(data) // STRIDE):
        offset = index * STRIDE
        cid = struct.unpack_from("<I", data, offset)[0]
        keys[cid] += 1
        if cid in (0, sentinel):
            continue
        slots = []
        for number in range(2):
            start = offset + 4 + number * 0x58
            key, year = struct.unpack_from("<IH", data, start)
            indices = []
            invalid = []
            for value in struct.unpack_from("<20i", data, start + 8):
                if value == -1:
                    break
                if 0 <= value < table_count:
                    indices.append(value)
                else:
                    invalid.append(value)
            slots.append(
                {
                    "slot": number,
                    "key": key,
                    "year": year,
                    "tables": indices,
                    "invalid_indices": invalid,
                }
            )
        entries.append({"index": index, "cid": cid, "slots": slots})
    return {
        "zero_entries": keys[0],
        "sentinel_entries": keys[sentinel],
        "key_counts": dict(sorted(keys.items())),
        "entries": entries,
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def capture(mem, cids, out, dump):
    getter = read_required(mem, BASE + 0x14B6A60, 8)
    if getter[:3] != b"\x48\x8b\x05" or getter[7] != 0xC3:
        raise ValueError(f"Unsupported owner getter: {getter.hex()}")
    owner_global = BASE + 0x14B6A60 + 7 + struct.unpack_from("<i", getter, 3)[0]
    owner = mem.u64(owner_global)
    if not owner:
        raise ValueError("Owner is not initialized")
    season = mem.u64(owner + 0x78)
    block = mem.u64(owner + 0x48)
    if not block:
        raise ValueError("Edit block is not initialized")
    table_base = read_immediate(mem, 0x158DF91, b"\x49\x8d\x82")
    table_count = read_immediate(mem, 0x158F381, b"\x81\xfb")
    header_count = read_immediate(mem, 0x14FD4E3, b"\x41\xb9")
    reg_base = read_immediate(mem, 0x154681F, b"\x49\x8d\x80")
    reg_count_offset = read_immediate(mem, 0x1546814, b"\x41\x8b\x88")
    reg_count = mem.u32(block + reg_count_offset)
    sentinel = mem.u32(BASE + 0x351AE28)
    if not (
        100 <= header_count <= 4096
        and 1 <= table_count <= 8192
        and header_count * STRIDE <= table_base < 0x10000000
        and reg_count is not None
        and reg_count <= 65536
    ):
        raise ValueError("Live layout exceeds validated bounds")
    header = read_required(mem, season, header_count * STRIDE) if season else b""
    tables = (
        read_required(mem, season + table_base, table_count * TABLE_STRIDE)
        if season
        else b""
    )
    regs = read_required(mem, block + reg_base, reg_count * 0x314)
    selected_regs = []
    for index in range(reg_count):
        offset = index * 0x314
        cid = struct.unpack_from("<I", regs, offset + 0x80)[0]
        if cid in cids:
            selected_regs.append(
                {
                    "index": index,
                    "reg": struct.unpack_from("<H", regs, offset)[0],
                    "cid": cid,
                    "kind": struct.unpack_from("<I", regs, offset + 0x84)[0],
                    "table_index": struct.unpack_from("<H", regs, offset + 0x2FC)[0],
                    "teams": struct.unpack_from("<H", regs, offset + 0x30C)[0] & 0x7F,
                    "flags": hex(struct.unpack_from("<I", regs, offset + 0x184)[0]),
                }
            )
    parsed = parse_header(header, table_count, sentinel) if season else None
    selected_ids = {reg["reg"] for reg in selected_regs}
    selected_tables = []
    table_keys = Counter()
    for index in range(table_count if season else 0):
        offset = index * TABLE_STRIDE
        key = struct.unpack_from("<I", tables, offset)[0]
        table_keys[key] += 1
        reg, year = struct.unpack_from("<HH", tables, offset)
        if reg in selected_ids:
            selected_tables.append(
                {
                    "index": index,
                    "reg": reg,
                    "year": year,
                    "rows": struct.unpack_from("<I", tables, offset + 0x6D8)[0],
                }
            )
    report = {
        "owner_global": hex(owner_global),
        "owner": hex(owner),
        "edit_block": hex(block),
        "standings": hex(season) if season else None,
        "layout": {
            "header_count": header_count,
            "table_base": hex(table_base),
            "table_count": table_count,
            "sentinel": sentinel,
            "reg_base": hex(reg_base),
            "reg_count_offset": hex(reg_count_offset),
            "reg_count": reg_count,
        },
        "header": parsed,
        "cid_present": (
            {str(cid): any(e["cid"] == cid for e in parsed["entries"]) for cid in cids}
            if parsed
            else {str(cid): None for cid in cids}
        ),
        "regulations": selected_regs,
        "selected_tables": selected_tables,
        "pool": {
            "zero_tables": table_keys[0],
            "sentinel_tables": table_keys[0xFFFFFFFF],
            "sha256": hashlib.sha256(tables).hexdigest(),
        },
        "owner_bytes": read_required(mem, owner, 0xB0).hex(),
    }
    if dump:
        for name, data in (
            ("header", header),
            ("tables", tables),
            ("regulations", regs),
        ):
            path = out.with_name(out.stem + f".{name}.bin")
            path.write_bytes(data)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--cid", nargs="+", type=int, default=[3035, 1030, 8])
    parser.add_argument("--label", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--dump", action="store_true")
    args = parser.parse_args()
    configure_api()
    pids = [args.pid] if args.pid else find_pid(b"FL_2027.exe")
    if len(pids) != 1:
        raise SystemExit(f"Expected exactly one FL_2027.exe process; found {pids}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    mem = Mem(pids[0])
    try:
        report = capture(mem, args.cid, args.out, args.dump)
    finally:
        mem.close()
    report.update(
        label=args.label,
        pid=pids[0],
        captured_at=datetime.now(timezone.utc).isoformat(),
    )
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary = {
        key: report[key]
        for key in (
            "label",
            "pid",
            "owner",
            "standings",
            "layout",
            "cid_present",
            "regulations",
            "selected_tables",
            "pool",
        )
    }
    summary["header_counts"] = (
        {
            key: report["header"][key]
            for key in ("zero_entries", "sentinel_entries", "key_counts")
        }
        if report["header"]
        else None
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
