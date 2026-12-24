"""Freeze the three lead-owned Wave 3 pair sets as serial mixed-owner batches."""
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage"
INPUTS = {
    "wave3-01": "143029cf440c",
    "wave3-02": "f02ad17775f851ce",
    "wave3-03": "b52d29a1ad497d95",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    locked.configure()
    for name, expected in INPUTS.items():
        source = COVERAGE / name
        pairs_path, stances_path, ids_path = (source / "pairs.csv", source / "stances.csv", source / "ids.txt")
        h.require(sha(pairs_path).startswith(expected), f"Unexpected {name} pair file")
        with pairs_path.open(encoding="utf-8-sig", newline="") as f:
            pairs = list(csv.DictReader(f))
        with stances_path.open(encoding="utf-8-sig", newline="") as f:
            stances_rows = list(csv.DictReader(f))
        h.require(len(pairs) == len(stances_rows) == 36, f"Unexpected {name} pair or stance count")
        stances = {}
        for row in stances_rows:
            key = (row["actor_id"], row["opponent"], row["role"])
            h.require(key not in stances, f"Duplicate stance row in {name}: {key}")
            h.require(row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                      f"Wave 3 native-order pack has a non-native stance: {key}")
            stances[key] = row
        h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stances),
                  f"Pair and stance keys differ for {name}")

        source_plan = HERE / f"{name}-source-plan"
        packed_plan = HERE / f"{name}-mixed-plan"
        h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
            ids_file=ids_path, pairs=pairs_path, exclude_runs=None,
            roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=source_plan))
        plan, checksum = h.read_plan(source_plan)
        h.require(not plan["skipped"], f"Unplanned pair rows in {name}: {plan['skipped']}")
        seen = set()
        for batch in plan["batches"]:
            for record in batch["records"]:
                key = (record["actor_id"], record["opponent"], record["role"])
                h.require(key in stances, f"Unmatched planned record in {name}: {key}")
                stance = stances[key]
                record["subject_stance"] = stance["subject_stance"]
                record["opponent_stance"] = stance["opponent_stance"]
                record["stance_case"] = stance["case"]
                seen.add(key)
        h.require(seen == set(stances), f"Missing curated pairs in {name}")
        plan["sha256"] = h.digest(plan)
        h.dump(source_plan / "plan.json", plan)

        m.mixed_plan(source_plan, packed_plan)
        packed, packed_hash = h.read_plan(packed_plan)
        records = [record for batch in packed["batches"] for record in batch["records"]]
        h.require(len(records) == 144, f"{name}: expected 144 locked rounds, found {len(records)}")
        h.require(all(record["subject_stance"] == record["opponent_stance"] == "AttackAnything"
                      for record in records), f"{name}: non-native stance was packed")
        h.dump(HERE / f"{name}-preflight.json", dict(
            status="verified", pairs_sha256=sha(pairs_path), stances_sha256=sha(stances_path),
            ids_sha256=sha(ids_path), source_plan_sha256=checksum, packed_plan_sha256=packed_hash,
            pairs=len(stances), subjects=len({key[0] for key in stances}), rounds=len(records),
            batches=len(packed["batches"]), owner_faction_pairs=sorted({tuple(batch["factions"])
                for batch in packed["batches"]})))
        print(f"{name}: {len(stances)} pairs / {len(records)} rounds / "
              f"{len(packed['batches'])} game batch(es), plan {packed_hash}")


if __name__ == "__main__":
    main()
