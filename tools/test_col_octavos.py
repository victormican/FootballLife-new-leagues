"""The Colombian Primera C promotion rule: all eight clubs that reached octavos go up except
the worst of its eight losers (tie points, tie GD, tie GF, campaign rate, stable slot).

    python tools/test_col_octavos.py

Needs zig (ZIG, PATH, the workspace copy, or the workspace tools/zig-*/zig.exe).
"""

import glob
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.join(HERE, "native")


def find_zig():
    z = os.environ.get("ZIG")
    if z and os.path.exists(z):
        return z
    z = shutil.which("zig")
    if z:
        return z
    found = sorted(
        glob.glob(os.path.join(os.path.dirname(HERE), "..", "tools", "zig-*/zig.exe"))
    )
    found += sorted(glob.glob("D:/dev/tools/zig-*/zig.exe"))
    return found[-1] if found else None


zig = find_zig()
if not zig:
    print("SKIPPED: no zig (set ZIG to zig.exe)")
    sys.exit(0)
out = os.path.join(tempfile.mkdtemp(), "test_col_octavos.exe")
subprocess.run(
    [
        zig,
        "cc",
        "-O2",
        "-fno-sanitize=undefined",
        "-w",
        os.path.join(NATIVE, "test_col_octavos.c"),
        "-o",
        out,
    ],
    check=True,
    cwd=NATIVE,
)
r = subprocess.run([out], capture_output=True, text=True, timeout=120)
sys.stdout.write(r.stdout)
assert r.returncode == 0, "the octavos promotion checks failed"
assert "ALL OK" in r.stdout
print("ok")
