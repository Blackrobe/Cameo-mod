"""Freeze the Dune stock-control roster as one owner-locked native-order batch."""
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "dune-01"
SOURCE = HERE / "dune-01-stock-source-plan"
PACKED = HERE / "dune-01-stock-mixed-plan"
EXPECTED = {
    "pairs.csv": "7e395985be2c4663",
    "stances.csv": "e2e69285710428c8",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    locked.configure()
    for name, expected in EXPECTED.items():
        h.require(sha(COVERAGE / name).startswith(expected), f"Unexpected Dune input: {name}")
    with (COVERAGE / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with (COVERAGE / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pairs) == len(stance_rows) == 36, "Expected 36 matched Dune pairs and stances")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate Dune stance row: {key}")
        h.require(row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"Dune stock control is not native-order: {key}")
        stances[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stances),
              "Dune stock pair/stance keys differ")
    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=COVERAGE / "ids.txt", pairs=COVERAGE / "pairs.csv", exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, source_sha = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Dune stock pairs skipped: {plan['skipped']}")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"Unmatched Dune stock record: {key}")
            record["subject_stance"] = record["opponent_stance"] = "AttackAnything"
            record["stance_case"] = stances[key]["case"]
            seen.add(key)
    h.require(seen == set(stances), "Dune stock plan omits curated pairs")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)
    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    records = [r for b in packed["batches"] for r in b["records"]]
    h.require(len(records) == 144 and len(packed["batches"]) == 1,
              "Dune stock plan is not one 144-round batch")
    h.dump(HERE / "dune-01-stock-preflight.json", dict(
        status="verified stock control", pairs_sha256=sha(COVERAGE / "pairs.csv"),
        stances_sha256=sha(COVERAGE / "stances.csv"), ids_sha256=sha(COVERAGE / "ids.txt"),
        source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        pairs=len(stances), rounds=len(records), stance="AttackAnything both sides"))
    print(f"Dune stock frozen: 36 pairs, {len(records)} rounds, plan {packed_sha}")


if __name__ == "__main__":
    main()
