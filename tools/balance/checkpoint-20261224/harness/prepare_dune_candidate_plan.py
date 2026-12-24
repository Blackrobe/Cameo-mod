"""Rebuild the Dune candidate's expected health from the frozen stock plan."""
import csv
import hashlib
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "dune-01-stock"
SOURCE = HERE / "dune-01-stock-mixed-plan"
OUT = HERE / "dune-01-candidate-mixed-plan"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    with (COVERAGE / "changed-hp.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    changes = {}
    for row in rows:
        actor_id = row["actor_id"]
        spec = dict(before_hp=int(row["before_hp"]), after_hp=int(row["after_hp"]), source=row["source"])
        if actor_id in changes:
            h.require(changes[actor_id] == spec, f"Inconsistent Dune HP rows for {actor_id}")
        changes[actor_id] = spec
    h.require(len(changes) == 6 and len(rows) == 36 and
              sum(spec["before_hp"] != spec["after_hp"] for spec in changes.values()) == 5,
              "Expected five HP changes plus one unchanged control across 36 pairs")
    plan, base_sha = h.read_plan(SOURCE)
    h.require(not OUT.exists(), "Dune candidate plan exists; refusing overwrite")
    affected = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            for field, actor_field in (("hp", "actor_id"), ("enemy_hp", "opponent")):
                actor_id = record[actor_field]
                if actor_id in changes:
                    change = changes[actor_id]
                    h.require(int(record[field]) == change["before_hp"],
                              f"Stock plan HP mismatch for {actor_id}: {record[field]}")
                    record[field] = change["after_hp"]
                    affected.add(actor_id)
    h.require(affected == set(changes), f"Dune candidate HP actor coverage mismatch: {affected ^ set(changes)}")
    plan["source_stock_plan_sha256"] = base_sha
    plan["candidate_hp_sha256"] = sha(COVERAGE / "changed-hp.csv")
    plan["candidate_hp_changes"] = changes
    plan["sha256"] = h.digest(plan)
    OUT.mkdir()
    h.dump(OUT / "plan.json", plan)
    checked, checksum = h.read_plan(OUT)
    records = [r for b in checked["batches"] for r in b["records"]]
    h.require(len(records) == 144 and len(checked["batches"]) == 1,
              "Dune candidate plan changed pack size")
    h.dump(HERE / "dune-01-candidate-plan-preflight.json", dict(
        status="verified", source_stock_plan_sha256=base_sha, candidate_plan_sha256=checksum,
        changed_hp_sha256=sha(COVERAGE / "changed-hp.csv"), changed_actor_ids=sorted(changes),
        rounds=len(records), pairs=len({(r["actor_id"], r["opponent"], r["role"]) for r in records}),
        same_order_as_stock=True))
    print(f"Dune candidate expected health rebuilt: 5 changes + 1 unchanged control / 36 pairs / "
          f"{len(records)} rounds; plan {checksum}")


if __name__ == "__main__":
    main()
