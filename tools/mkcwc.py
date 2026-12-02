r"""python mkcwc.py --base <pesdb dir> --out <livecpk root> [--cid 900] [--reg 850] [--ko 851] [--dry]

Add a SECOND Club World Cup: a 32-club competition of our own, played every four years by
fl26swiss.dll from a `ccup` line of fl26world.txt. The game's own annual competition
(competition 1, regulation 1) is renamed to "FIFA Intercontinental Cup" and played in its
current six-team, five-match format by the `fl26_swiss_icc` driver; only its labels are changed
here. The new competition is "FIFA Club World Cup" and is built from shapes the engine already
plays:

  regulation --reg        the group stage, copied from the Copa Libertadores' (reg 9: 32 clubs,
                          eight groups, eight replicas), with the rounds word changed so each
                          group is played once round, as the World Cup's group stage declares it.
                          Its replicas become reg + 1024, reg + 2048 ... reg + 8192.
  regulation --ko         the knockout, copied from the shipped Club World Cup's four-club
                          knockout (the format template), with its club count raised to 16.

A new Competition.bin row is appended, cloned from the shipped Club World Cup's, so the game
can show the new competition in its menus. CompetitionEntry rows are not touched: the field is
chosen from league tables at run time (the world file's ccup entry list).

--dry prints the plan and writes nothing.
"""

import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M

R_BACK, R_GROUP, R_ROUNDS_DW = 0x06, 0x0A, 0x10
REPLICA_STEP, NO_GROUP = 1024, 255
NAMES = slice(M.R_NAME, M.R_NAME + M.NAME_SLOTS * M.NAME_SLOT)
HOME_NAME = "FIFA Club World Cup"
HOME_CODE = "FIFA_CLUB_WORLD_CUP"
NATIVE_CID, NATIVE_REG = 1, 1
NATIVE_NAME = "FIFA Intercontinental Cup"
NATIVE_CODE = "FIFA_INTERCONTINENTAL_CUP"
GROUPS_FROM = 9  # Copa Libertadores group stage
GROUPS, CLUBS, KO_CLUBS = 8, 32, 16


def rid(r):
    return int.from_bytes(r[M.R_ID : M.R_ID + 2], "little")


def main():
    a = sys.argv[1:]
    get = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    base, out = get("--base"), get("--out")
    if not base or (not out and "--dry" not in a):
        print(__doc__)
        return 1
    cid, reg, ko = (
        int(get(k, d)) for k, d in (("--cid", "900"), ("--reg", "850"), ("--ko", "851"))
    )
    M.CID_WIDE = True

    comp, regs, ents = (
        M.load(base, n)
        for n in (
            "Competition.bin",
            "CompetitionRegulation.bin",
            "CompetitionEntry.bin",
        )
    )
    C = [bytearray(comp[i : i + M.COMP]) for i in range(0, len(comp), M.COMP)]
    R = [bytearray(regs[i : i + M.REG]) for i in range(0, len(regs), M.REG)]
    used_cid = {M.comp_cid(c) for c in C}
    used_reg = {rid(r) for r in R}
    if cid in used_cid:
        raise SystemExit(
            "competition %d is taken in this world; pick another --cid" % cid
        )
    ids = [reg] + [reg + REPLICA_STEP * (g + 1) for g in range(GROUPS)] + [ko]
    taken = sorted({i for i in ids if i in used_reg})
    if taken:
        raise SystemExit(
            "regulation %s taken in this world; pick another --reg/--ko" % taken
        )
    # A stage id (stage << 10 | base) is the same cup base: base 176, stage 2
    # is 2224. The base must be in the cup band, the stage may be any.
    base_reg = reg & (REPLICA_STEP - 1)
    if not 175 < base_reg < REPLICA_STEP or not 175 < ko < REPLICA_STEP:
        raise SystemExit("--reg and --ko want free ids between 176 and 1023")

    native = [r for r in R if M.reg_cid(r) == NATIVE_CID]
    if len(native) != 1 or rid(native[0]) != NATIVE_REG:
        raise SystemExit(
            "competition 1 is not the shipped one-row Club World Cup here "
            "(%d rows: %s)" % (len(native), [rid(r) for r in native])
        )
    old = native[0]
    # Only the labels change on the shipped annual competition here; fl26swiss.dll's icc
    # driver plays its five rounds. FIFA calls it the Intercontinental Cup now.
    ni = next(
        i // M.COMP
        for i in range(0, len(comp), M.COMP)
        if M.comp_cid(comp, i) == NATIVE_CID
    )
    nc = bytearray(C[ni])
    M.put(nc, M.CODE_OFF, NATIVE_CODE, M.COMP - M.CODE_OFF)
    C[ni] = nc
    # A five-round knockout (32 -> 16 -> 8 -> 4 -> 2 -> 1) so the game creates all five fixture
    # records the icc driver fills. The competition still plays only five matches a year; the
    # higher declared size only gives it the rounds the real Intercontinental Cup has.
    old[M.R_TEAMS] = (old[M.R_TEAMS] & 0xC0) | 32
    M.put_names(old, 0, NATIVE_NAME)
    src = [r for r in R if rid(r) & 0x3FF == GROUPS_FROM and M.reg_cid(r) == 5]
    master = [r for r in src if r[R_GROUP] == NO_GROUP]
    reps = sorted((r for r in src if r[R_GROUP] != NO_GROUP), key=lambda r: r[R_GROUP])
    if (
        len(master) != 1
        or len(reps) != GROUPS
        or (master[0][M.R_TEAMS] & 0x3F) != CLUBS
    ):
        raise SystemExit(
            "the Libertadores group stage is not 32 clubs in 8 replicas here "
            "(%d master, %d replicas)" % (len(master), len(reps))
        )

    c = bytearray(next(r for r in C if M.comp_cid(r) == NATIVE_CID))
    M.set_comp_cid(c, cid)
    M.put(c, M.CODE_OFF, HOME_CODE, M.COMP - M.CODE_OFF)

    new = []
    for r in master + reps:
        g = bytearray(r)
        g[M.R_BELOW : M.R_BELOW + 2] = bytes(2)
        M.set_reg_cid(g, cid)
        grp = g[R_GROUP]
        g[M.R_ID : M.R_ID + 2] = (
            reg if grp == NO_GROUP else reg + (grp + 1) * REPLICA_STEP
        ).to_bytes(2, "little")
        if grp != NO_GROUP:
            g[R_BACK : R_BACK + 2] = reg.to_bytes(2, "little")
        dw = int.from_bytes(g[R_ROUNDS_DW : R_ROUNDS_DW + 4], "little")
        dw = (dw & ~(7 << 12)) | (1 << 12)  # once round
        g[R_ROUNDS_DW : R_ROUNDS_DW + 4] = dw.to_bytes(4, "little")
        # +0x0f bits 0-5 are the competition's own, not the borrowed stage's: 0 is the
        # Club World Cup's, the same as the native one's.
        g[0x0F] = (g[0x0F] & 0xC0) | (old[0x0F] & 0x3F)
        M.put_names(g, 0, HOME_NAME)
        new.append(g)
    k = bytearray(old)
    k[M.R_ID : M.R_ID + 2] = ko.to_bytes(2, "little")
    k[M.R_BELOW : M.R_BELOW + 2] = bytes(2)
    M.set_reg_cid(k, cid)
    k[M.R_TEAMS] = (k[M.R_TEAMS] & ~0x3F) | KO_CLUBS
    M.put_names(k, 0, HOME_NAME)
    new.append(k)

    print(
        "Home Club World Cup (competition %d, %d rows added next to native competition %d):"
        % (cid, len(new), NATIVE_CID)
    )
    for g in new:
        dw = int.from_bytes(g[R_ROUNDS_DW : R_ROUNDS_DW + 4], "little")
        print(
            "   reg %5d  kind %d  clubs %2d  group %3d  back %d  groups %d  rounds %d  single %d"
            % (
                rid(g),
                g[M.R_TYPE],
                g[M.R_TEAMS] & 0x3F,
                g[R_GROUP],
                int.from_bytes(g[R_BACK : R_BACK + 2], "little"),
                dw & 0x1F,
                (dw >> 12) & 7,
                (dw >> 29) & 1,
            )
        )
    if "--dry" in a:
        print("dry run: nothing written")
        return 0

    C.append(c)
    R.extend(new)
    M.write_tables(out, b"".join(C), b"".join(R), bytes(ents))
    print("written to %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
