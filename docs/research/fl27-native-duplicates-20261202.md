# Native leagues, their copies and the Classics - 2026-12-02

Scope: `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`.

## What was measured

| Item | Value |
|---|---:|
| Teams | 16,293 |
| Distinct team names | 11,933 |
| Names repeated | 3,907 |
| Extra copies | 4,360 |
| Competition names that appear twice | 168 |
| Of those, exact clone pairs (same club names, different ids) | 151 |

Examples: `A-League Men` (cid 130 native, 522 world), `Bahraini Premier League` (131/523),
`Egyptian Premier League` (180/59), `Jupiler Pro League` (111, native only).  Adelaide United is
`72289` in the native A-League and `76595` in the world's; both exist, each in its own league.

## The Classics did not take teams from leagues

The 242 Classics teams are separate ids (`81541`...), each in its Classics competition only.  No
Classics team shares an id with any other competition.  Every one of the 1,747 world leagues has
exactly the entries its `clubs=` says.  What the player sees in Classics is a **clone** of a real
club (`Manchester United Classics`, `Kiyovu Sport Classics`), not the club itself.

## Native competitions that lost clubs

Against the game's own tables (`pesdb/_base`):

- `J2 League` (cid 44): 20 -> 17; Albirex Niigata, Shonan Bellmare and Yokohama FC now live in
  cid 147/771.
- `Ligue 2` (cid 68): 21 -> 18; Amiens, Bastia, Clermont, Le Mans, ESTAC, Caen and Valenciennes
  now live in cid 272/12/18.

Some of those moves are legitimate (Le Mans and ESTAC are in Ligue 1 in this world); others are
the duplication above.

## The club list that shows one club

`fl26clubs` was **not installed**: the module in `modules` was stale and answered
`install FAILED (status 10)`.  The DLL built from `tools/native/fl26clubs.c` installs:

```
fl26clubs: fl26slots is loaded -- 2048 slots, counts at +0x59168, capacities at 163402300,
           lists from 163400300
fl26clubs: readers and the setter replaced, 7 slot(s) served from our regulations,
           512 club(s) kept out of the pools
```

That serves the pool slots (national teams, Classics, "other clubs"), not the club leagues: their
lists are the game's own, built at boot from the live regulations.  178 regulation ids are shared
by several competitions (the Belgian league's 115 by thirteen, among them one-team Sub sides), so
a competition can be left with another's club list.  Making the Belgian id unique made its row
disappear, so the id/lookup relationship needs the binary search at `0x1414b7fe0` read before any
renumbering; the experiment was reverted.

## Backup

`livecpk/menu-restore-20261202-135203` (tables and world), `modules/fl26clubs.dll.before-20261202`,
`pesdb/CompetitionRegulation.bin.before-rid-test`.

## Correction (2026-12-02, later)

The regulation ids are **not** duplicated: the only repeated key is 0 (179 empty records).  The
earlier "178 ids shared" figure came from counting the wrong field.

The live regulation of a native league holds the right clubs.  Read at run time, with the
caps' relocated array (`block + 0x5b6d0bf0`, stride `0x314`):

| key | competition | live clubs |
|---|---|---:|
| 17 | Premier League | 20 |
| 18 | Serie A | 20 |
| 50 | Bundesliga | 18 |
| 115 | Jupiler Pro League | 18 (174 Anderlecht, 5191, ...) |

Yet the Select Team row of the same league carries **one** club.  So the row is not built from
the live regulation: it is the live team array's block for that competition, and the block is one
row long.  Changing a native regulation's id to a free one makes its row disappear entirely (the
game maps the competition to its own id), so the ids are not the lever.  The remaining work is
the block the fill gives each competition in the live team array.

The LaLiga experiment was reverted (`CompetitionRegulation.bin.before-laliga-test`).

## Serving the native leagues from our regulations (2026-12-02, later)

The live regulation of a native league holds its clubs (Premier 20, Jupiler 18), but the Select
Team row carries one.  `fl26clubs` can answer a slot's count and clubs from a regulation, so the
world can serve those rows itself:

- `sider/experimental/fl26clubs.lua` reads a new line, `serveslot <slot> <regulation>`, and adds
  it to the slots it serves (no other module reads that line).
- `tools/native/fl26clubs.c`: `MAX_CFG` 16 -> 128.
- The installed world carries twelve lines for the native leagues that show one club:
  `7 17` Premier, `8 20` Ligue 1, `10 21` Eredivisie, `11 19` LaLiga, `12 22` Liga Portugal,
  `13 29` Brasileirao A, `51 80` LaLiga 2, `52 81` Ligue 2, `88 115` Jupiler, `91 116` Mir,
  `96 118` Super Lig, `119 162` Saudi Pro League.

The DLL installs with 22 slots served, but `rebuild()` still returns 0 for those slots: the
regulation lookup `0x1414bb000` (behind `fl26compcache`'s jump) does not hand back the record the
DLL expects.  A `DBG rebuild` line now logs the pointer and the key it read; the next run shows
which half fails.  Until then the hook leaves the game's list untouched, so nothing is worse.

### Result (verified in game, 2026-12-02)

The rows now carry the whole list:

| slot | competition | clubs |
|---|---|---:|
| 7 | Premier League | 20 |
| 8 | Ligue 1 | 18 |
| 10 | Eredivisie | 18 |
| 11 | LaLiga | 20 |
| 12 | Liga Portugal Betclic | 18 |
| 13 | Brasileirao Serie A | 20 |
| 41 | Cambodian Premier League | 11 |
| 51 | LaLiga 2 | 22 |
| 52 | Ligue 2 BKT | 18 |
| 68 | Kuwaiti Premier League | 12 |
| 88 | Jupiler Pro League | 18 |
| 91 | Mir Russian Premier Liga | 16 |
| 96 | Trendyol Super Lig | 18 |
| 119 | Saudi Pro League | 18 |

Verified again after installing the clean DLL (no debug build): the fourteen rows above, and no
`DBG` line in `sider.log`.

`serveslot` is the line: `sider/experimental/fl26clubs.lua` reads it and hands the pair to the
DLL, which answers that slot's count and clubs from the regulation.  The installed world carries
the fourteen lines above; `MAX_CFG` is 128.  No game table is changed.