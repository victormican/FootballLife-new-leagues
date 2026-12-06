#!/bin/sh
# Build fl26cup.dll with zig. ZIG wins; otherwise the workspace tools folder is searched,
# then PATH. The first argument is the output path.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/fl26cup.dll}"
if [ -z "${ZIG:-}" ]; then
  for z in "$HERE"/../../../tools/zig-*/zig.exe; do
    [ -x "$z" ] && ZIG="$z" && break
  done
fi
[ -n "${ZIG:-}" ] || ZIG=zig
"$ZIG" cc -shared -target x86_64-windows-gnu -O2 -s -o "$OUT" "$HERE/fl26cup.c" -lkernel32
echo "built: $OUT"
