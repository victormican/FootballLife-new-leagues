"""Extract the 2026 Colombian Primera C groups from the Spanish Wikipedia wikitext.

    python tools/extract_primera_c.py [path/to/primera_c_2026.wiki]

Writes tools/data/primera_c_2026.json. The input is the `wikitext` property of
https://es.wikipedia.org/wiki/Primera_C_2026_(Colombia) (downloaded with the MediaWiki API).
Nothing is guessed: one entry per `|nombre_XXX=` line of each group's Football table.
"""

import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = "https://es.wikipedia.org/wiki/Primera_C_2026_(Colombia)"
WIKI = os.path.join(ROOT, "out", "primera_c_2026.wiki")
OUT = os.path.join(HERE, "data", "primera_c_2026.json")


def clean(raw):
    s = raw
    for _ in range(4):
        s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
        s = re.sub(r"<ref[^>]*/>", "", s)
        s = re.sub(r"\{\{refn\|.*?\}\}", "", s, flags=re.S)
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"\s+", " ", s).strip(" |")
    s = "".join(c for c in unicodedata.normalize("NFC", s) if c not in "\u200b\ufeff")
    return s


def extract(text):
    zone = ""
    rows = []
    for m in re.finditer(r"^={3,4} (Zona [^=]+|Grupo \d+) =+\s*$", text, re.M):
        head = m.group(1)
        if head.startswith("Zona"):
            zone = head[5:]
            continue
        end = re.search(r"^==== (?:Grupo \d+|Zona )", text[m.end() :], re.M)
        block = text[m.end() : m.end() + end.start() if end else len(text)]
        for raw in re.findall(r"^\|nombre_[A-Z0-9]+=(.+)$", block, re.M):
            city = re.search(r"\{\{bandera\|([^}]*)\}\}", raw)
            name = clean(raw)
            if name:
                rows.append(
                    {
                        "group": int(head.split()[1]),
                        "zone": zone,
                        "name": name,
                        "city": city.group(1) if city else "",
                    }
                )
    counts = {}
    for r in rows:
        counts[r["name"]] = counts.get(r["name"], 0) + 1
    groups = []
    for r in rows:
        if not groups or groups[-1]["group"] != r["group"]:
            groups.append({"group": r["group"], "zone": r["zone"], "teams": []})
        name = r["name"]
        if counts[name] > 1 and r["city"]:
            name = "%s (%s)" % (name, r["city"])
        groups[-1]["teams"].append(name)
    return groups


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else WIKI
    text = open(path, encoding="utf-8").read()
    groups = extract(text)
    if len(groups) != 27:
        raise SystemExit("expected 27 groups, got %d" % len(groups))
    data = {
        "source": SOURCE,
        "declared_participants": 219,
        "note": "Wikipedia's infobox declares 219 clubs (cut of 4 September 2026); its 27 group "
        "tables list 221 clubs, including those later withdrawn or expelled.",
        "groups": groups,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    sizes = [len(g["teams"]) for g in groups]
    print("wrote", OUT, len(groups), "groups,", sum(sizes), "clubs")
    print("sizes", sizes)


if __name__ == "__main__":
    main()
