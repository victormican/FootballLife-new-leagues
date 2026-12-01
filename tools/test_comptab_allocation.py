from pathlib import Path
import re
import unittest

from lupa import luajit21

SOURCE = Path(__file__).resolve().parents[1] / "sider/experimental/fl26comptab.wide.lua"


class FlagAllocationTests(unittest.TestCase):
    def run_flags(self, slots, smoke):
        source = SOURCE.read_text(encoding="utf-8")
        source = re.sub(r"local NSLOTS = \d+", f"local NSLOTS = {slots}", source)
        source = source[:source.index("\n-- The Kick Off and Edit team lists")]
        rt = luajit21.LuaRuntime(encoding=None)
        rt.execute(b"""
allocations = {}
writes = {}
ffi = {
    C = {VirtualAlloc = function(addr, size)
        allocations[addr] = math.ceil(size / 4096) * 4096
        return addr
    end},
    cast = function(kind, value) return value end,
    copy = function(addr, data)
        assert(#data <= allocations[addr], "flag copy exceeds committed allocation")
        copied = data
    end
}
function log(message) end
memory = {
    read = function(addr, size) return prologue end,
    unpack = function(kind, data) return 0x1000 end,
    write = function(addr, data) writes[addr] = data end
}
""")
        prologue = bytes.fromhex("48895c240855488d6c24a94881ecd0000000")
        if smoke:
            prologue = bytes.fromhex("e900100000") + prologue[5:]
        rt.globals().prologue = prologue
        fn = rt.execute(source.encode() + b"\nreturn install_flags")
        fn(rt.table_from({slots - 1: 235}), 1)
        copied = rt.globals().copied
        self.assertEqual(len(copied), 0x3b + slots * 2)
        self.assertEqual(copied[-2:], bytes([235, 0]))
        self.assertEqual(copied[0x3b:0x3d], b"\xff\xff")
        self.assertEqual(len(rt.globals().writes[0x140c950d0]), 5)

    def test_allocation_across_page_boundary(self):
        for slots in (465, 2018, 2019, 2048, 4096):
            for smoke in (False, True):
                with self.subTest(slots=slots, smoke=smoke):
                    self.run_flags(slots, smoke)


class WideLayoutTests(unittest.TestCase):
    def test_edit_list_allocation(self):
        source = (SOURCE.parent / "fl26editlist.wide.lua").read_text(encoding="utf-8")
        rt = luajit21.LuaRuntime(encoding=None)
        build = rt.execute(source[:source.index("\n-- The world file:")].encode() + b"\nreturn build")
        expr = re.search(r"fl26editlist_VirtualAlloc\(ffi.cast\(\"void\*\", pref\), (.*?), 0x3000", source).group(1)
        allocate = rt.eval(("function(slots) return " + expr + " end").encode())
        for count in (465, 960, 961, 1731, 2048):
            slots = rt.table_from(list(range(count)))
            body = build(0x15e800000, slots)
            self.assertLessEqual(len(body), allocate(slots))
            self.assertEqual(body[-4:], b"\xff\xff\xff\xff")

    def test_link_tables_do_not_overlap(self):
        source = (SOURCE.parent / "fl26catlist.wide.lua").read_text(encoding="utf-8")
        maximum, offset = map(int, re.search(r"local LINKS_MAX, LINKS_TBL = (\d+), (\d+)", source).groups())
        stride = int(re.search(r"into\[k\] = rel32\(s\[1\] \+ 5, stub \+ (0x[0-9a-f]+)", source).group(1), 16)
        lower = int(re.search(r"install_lower\(stub \+ (0x[0-9a-f]+)", source).group(1), 16)
        size = offset + 2 * (maximum + 1)
        self.assertLessEqual(size, stride)
        self.assertLessEqual(stride + size, lower)
        self.assertLessEqual(lower + size, 0x9000)


if __name__ == "__main__":
    unittest.main()
