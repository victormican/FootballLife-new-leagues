# Team handle 15 bits: inventory (2026-12-01)

The team handle is `team_id << 14 | row` (14 bits of row).  The format ceiling is
16,380 rows (`0x3FFC`; 0x3FFD-0x3FFF are reserved at `0x1414bca80`), so 1,000
new teams (17,051 total) cannot fit without widening the row to 15 bits.  This
is a format change, not a cap: `tools/patchset.py --caps teams=N` refuses N >
16,380 by design.

## Unpack sites found (exe, .trace)

| function | sites | role |
|---|---|---|
| `0x141261ca0` | 0x141261d6d, d78, dad, db9 (`and reg,0x3fff`) | regulation copier |
| `0x14128a0c0` | 0x14128a3be, 3ef, 3fc, ac82 (`shr 0xe`), aed7, af05, af11 | season `set_regulation_teams` caller |
| `0x141323609` | 21 sites (0x14132367a..b64) | standings / club lookup |
| `0x141365110` | 747, 751, 784, 795, 7a4, 82f, 839 | calendar / fixture club slots |
| `0x1414bca80` | 0x1414bca95, abc, ac8, ae5, b0c | reserved handles / team lookup |
| `0x141522b50` | 0x141522bc0, bcb | `set_regulation_teams` |
| `0x140f32470` | 0x140f324eb, 4f5, 0x140f32511 | season setup, team array stride 0x690 |

Patterns: `0x3fff` -> `0x7fff`, `0xffffc000` -> `0xffff8000`, `shr 0xe` -> `shr 0xf`.

## What is still missing

- **Packing site.** The exe builds the handle at load; a 306-instruction scan of
  `shl reg,0xe` and 22k mask uses has not isolated the one that combines the team
  id with the row.  It must be found with a test team at row 16,384 and a dump.
- **Native DLLs.** `fl26clubs.c` (`HANDLE_SHIFT 14`), `fl26join.c`, `fl26chain.c`,
  `fl26swiss.c`, `fl26match.c` all unpack the low 14 bits; they need a
  `TEAM_SHIFT` build at 15.
- **Builder.** The disk `CompetitionEntry.bin` holds plain team ids; the game
  packs the handle at load.  A future builder must pack 15 bits, or a post-load
  converter must shift the live array.
- **Save / mlcopy.** The save copy stores the handles; old saves do not load.
- **Sentinels.** `0x3ffff` (18-bit tag sentinel) and the pads `0x3ffff` / `0xffffffff`
  need the 17-bit-tag equivalents checked against `fl26swiss.c:2331` and `fl26clubs.c`.

## Test plan (needs a copy; current world is the backup)

1. Generate a caps set with `teams=17060` and the current player cap, without the
   15-bit patches; confirm the game boots with 16,051 teams (array growth only).
2. Add 400 dummy teams so the last row is >16,383 and a test league whose entries
   point at it.  Boot; the first crash dump identifies the first unpatched site.
3. Patch that site, repeat.  Once the packing site is known, generate the 15-bit
   set, rebuild the DLLs with `TEAM_SHIFT=15`, and test Select Team, a match and
   save/load.
