"""Team handle maths for the 15-bit experiment (docs/research/teamwide15-inventory.md).

The engine's team handle is `team_id << 14 | row` (14 bits of row).  The 15-bit
variant keeps the same team id and row but shifts the tag one bit more:
`team_id << 15 | row`.  This module only does the maths and a self-test; the exe
packing site is still unknown, so nothing here is installed.
"""

import sys

LOW14 = 0x3FFF
LOW15 = 0x7FFF
PADS = {0, 0x3FFFF, 0xFFFFFFFF}


def pack15(h14):
    """14-bit handle -> 15-bit handle; pads and sentinels stay as they are."""
    if h14 in PADS:
        return h14
    return ((h14 & ~LOW14) << 1) | (h14 & LOW14)


def unpack14(h15):
    """15-bit handle -> 14-bit handle (the inverse of pack15)."""
    if h15 in PADS:
        return h15
    return ((h15 & ~LOW15) >> 1) | (h15 & LOW15)


def split(h14):
    return h14 >> 14, h14 & LOW14


def self_test():
    cases = [(101 << 14) | 20, (71578 << 14) | 16383, (1 << 14) | 0, (900 << 14) | 384]
    for h in cases:
        g = pack15(h)
        assert g == (split(h)[0] << 15) | split(h)[1], hex(h)
        assert unpack14(g) == h, hex(h)
        assert split(h)[0] == g >> 15, hex(h)
        assert split(h)[1] == g & LOW15, hex(h)
    for pad in PADS:
        assert pack15(pad) == pad and unpack14(pad) == pad
    print("teamwide maths: %d handles round-trip, pads untouched" % len(cases))


if __name__ == "__main__":
    self_test()
    sys.exit(0)
