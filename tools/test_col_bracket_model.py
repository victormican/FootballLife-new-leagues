"""Primera C game model: 64 qualifiers from the real 27 groups, and a bracket that reaches a
champion. Guards the 88-vs-64 truncation and the semifinal that used to make only one tie."""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
fails = []


def ok(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        fails.append(what)


src = open(
    os.path.join(HERE, "native", "colombia_primera_c_engine.h"), encoding="utf-8"
).read()
groups = json.load(
    open(os.path.join(HERE, "data", "primera_c_2026.json"), encoding="utf-8")
)["groups"]

q = re.search(r"static int col_group_quota\(uint16_t greg\)\s*\{(.*?)\n\}", src, re.S)
ok(
    bool(q) and re.search(r"return\s+2\s*;", q.group(1)) is not None,
    "two qualifiers per real group",
)
ng, nclubs = len(groups), sum(len(g["teams"]) for g in groups)
ok(ng == 27, "27 real regional groups")
ok(nclubs == 221, "221 published club names")
ok(ng * 2 + 10 == 64, "54 group winners + 10 best thirds = 64 into Segunda Fase")

need = re.search(r"static int pc_need\(int r\).*?\{([^}]*)\}", src, re.S)
ties = [int(x) for x in re.findall(r"\d+", need.group(1))] if need else []
ok(ties == [32, 16, 8, 4, 2, 2, 1], "round sizes 32 16 8 4 2 2 1")
ok(ties[:1] == [64 // 2], "Segunda Fase has 32 ties from the 64 qualifiers")
ok(ties[1:4] == [16, 8, 4], "Tercera/Cuarta/Quinta halve on")
ok(ties[2] == 8, "Cuarta Fase is octavos: eight ties, so 15 ascend (- the worst loser)")
ok(ties[4] == ties[3] // 2, "Sexta Fase halves Quinta")
ok(ties[5] == ties[4], "Semifinales re-use Sexta's two winners and two losers")
ok(ties[6] == ties[5] // 2, "one final tie produces the champion")
ok(
    "semi[2] =" in src
    and "semi[3] =" in src
    and "pc_pair(cl + n, semi[0], semi[3]" in src,
    "semifinals make two ties, not one",
)
ok(
    "fl26_swiss_promoted_all"
    in open(os.path.join(HERE, "native", "fl26chain.c"), encoding="utf-8").read(),
    "chain delegates the 255 flag to the promoted-all export",
)

print("FAILED" if fails else "ALL OK")
raise SystemExit(1 if fails else 0)
