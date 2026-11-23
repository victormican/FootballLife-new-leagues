"""Reconstruct issue #167's recipe and audit its database dependencies."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

import pesdb


BASE_HASH = "577e82e9b2997c349414f1a80ea820ba9a5afb59754458e7386987676de51af6"
WORLD_HASH = "8ab511e89eeea01d92ba514ee3dc5d8c5d9ffeef8977e79242a563e8fc818fa0"
ROOT = "SiderAddons/livecpk/_FL26Megapack/"
TABLES = ("Team", "Competition", "CompetitionEntry", "CompetitionRegulation")


def decode_table(data):
    return pesdb.wesys_unpack(data) if data[3:8] == b"WESYS" else data


def reconstruct_recipe(base, patch):
    actual = hashlib.sha256(base).hexdigest()
    if actual != BASE_HASH:
        raise ValueError(f"Wrong GigaPack recipe: {actual}, expected {BASE_HASH}")
    with tempfile.TemporaryDirectory(prefix="fl27-brasil-") as folder:
        path = Path(folder)
        (path / "fl26world.txt").write_bytes(base.replace(b"\r\n", b"\n"))
        (path / "recipe.patch").write_bytes(patch.replace(b"\r\n", b"\n"))
        subprocess.run(
            [
                "git",
                "-c",
                "core.autocrlf=false",
                "apply",
                "--unidiff-zero",
                "recipe.patch",
            ],
            cwd=path,
            check=True,
            capture_output=True,
        )
        result = (path / "fl26world.txt").read_bytes()
    actual = hashlib.sha256(result).hexdigest()
    if actual != WORLD_HASH:
        raise ValueError(f"Reconstructed recipe differs from author checksum: {actual}")
    return result


def inspect_dependencies(text, tables):
    teams = pesdb.team_rows(decode_table(tables["Team"]))
    entries = pesdb.entry_rows(decode_table(tables["CompetitionEntry"]))
    regs = pesdb.rows(decode_table(tables["CompetitionRegulation"]), 2352)
    reg_ids = {int.from_bytes(row[2:4], "little") for row in regs}
    federation_rows = []
    serie_d_rows = []
    leagues = []
    for line in text.splitlines():
        if line.startswith("brpickuf "):
            _, slot, ids, name = line.split(" ", 3)
            for tid in map(int, ids.split(",")):
                federation_rows.append(
                    {
                        "team_id": tid,
                        "federation": name,
                        "selector_slot": int(slot),
                        "name": teams.get(tid, {}).get("name", ""),
                        "status": "present" if tid in teams else "missing_identity",
                    }
                )
        elif line.startswith("brseriedgroup "):
            _, group, reg, cid, ids = line.split()
            for tid in map(int, ids.split(",")):
                serie_d_rows.append(
                    {
                        "team_id": tid,
                        "group": int(group),
                        "regulation": int(reg),
                        "competition": int(cid),
                        "name": teams.get(tid, {}).get("name", ""),
                        "status": "present" if tid in teams else "missing_identity",
                    }
                )
        elif line.startswith("league "):
            head, name = line.split(" name=", 1)
            fields = dict(re.findall(r"(\w+)=(\S+)", head))
            rid = int(head.split()[1])
            if fields.get("country") in ("144", "146"):
                leagues.append(
                    {
                        "regulation": rid,
                        "competition": int(fields["cid"]),
                        "country": int(fields["country"]),
                        "name": name,
                        "clubs": int(fields["clubs"]),
                        "regulation_present": rid in reg_ids,
                    }
                )
    referenced = {row["team_id"] for row in federation_rows + serie_d_rows}
    retained = {}
    for label, rid in (("Serie A", 29), ("Serie B", 163)):
        row = next((r for r in regs if int.from_bytes(r[2:4], "little") == rid), None)
        if row is None:
            raise ValueError(f"Existing {label} regulation {rid} is missing")
        cid = row[8] | row[0x910] << 8
        membership = sorted(e["team"] for e in entries if e["comp"] == cid)
        if len(membership) != 20 or len(set(membership)) != 20:
            raise ValueError(
                f"{label}: expected 20 distinct existing clubs, got {membership}"
            )
        retained[label] = {
            "regulation": rid,
            "competition": cid,
            "team_ids": membership,
        }
    return {
        "base_recipe_sha256": BASE_HASH,
        "reconstructed_recipe_sha256": WORLD_HASH,
        "installed": False,
        "base_team_count": len(teams),
        "preserved_national_leagues": retained,
        "federation_count": len({r["federation"] for r in federation_rows}),
        "selector_club_count": len(federation_rows),
        "selector_missing_count": sum(
            r["status"] != "present" for r in federation_rows
        ),
        "serie_d_club_count": len(serie_d_rows),
        "serie_d_missing_count": sum(r["status"] != "present" for r in serie_d_rows),
        "unresolved_team_ids": sorted(referenced - teams.keys()),
        "federation_clubs": federation_rows,
        "serie_d_clubs": serie_d_rows,
        "leagues": leagues,
        "limitations": [
            "The club-reference audit covers brpickuf and brseriedgroup, not every native directive.",
            "The patch contains club IDs, not the names or squads of the absent Team.bin rows.",
            "This is a reconstruction workspace, not an installable world.",
        ],
    }


def prepare_world(archive, recipe_patch, destination):
    if destination.exists():
        raise ValueError(
            f"Destination already exists; choose a new directory: {destination}"
        )
    with zipfile.ZipFile(archive) as package:
        base = package.read(ROOT + "fl26world.txt")
        tables = {
            name: package.read(ROOT + f"common/etc/pesdb/{name}.bin") for name in TABLES
        }
    world = reconstruct_recipe(base, recipe_patch.read_bytes())
    report = inspect_dependencies(world.decode("utf-8"), tables)
    destination.mkdir(parents=True)
    (destination / "fl26world.txt").write_bytes(world)
    (destination / "dependency-audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream, fieldnames=["team_id", "federation", "selector_slot", "name", "status"]
    )
    writer.writeheader()
    writer.writerows(report["federation_clubs"])
    (destination / "federation-identities.csv").write_text(
        stream.getvalue(), encoding="utf-8-sig", newline=""
    )
    print(f"Recipe matches author checksum: {WORLD_HASH}")
    print("Existing Serie A/B: 20 clubs each; no replacements generated")
    print(f"Federations: {report['federation_count']}")
    print(
        f"Selector clubs: {report['selector_club_count']}; missing identities: {report['selector_missing_count']}"
    )
    print(
        f"Serie D: {report['serie_d_club_count']}; missing identities: {report['serie_d_missing_count']}"
    )
    print(f"Audit: {destination / 'dependency-audit.json'}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gigapack", type=Path, required=True)
    parser.add_argument("--recipe-patch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare_world(args.gigapack, args.recipe_patch, args.output)


if __name__ == "__main__":
    main()
