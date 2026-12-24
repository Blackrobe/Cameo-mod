"""Freeze the lead-owned Corrino extended native-order pack."""
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "combat-coverage" / "corrino-extended-01"
PAIR_SHA_PREFIX = "47deee64c9b27a67"
PLAN = HERE / "corrino-extended-01-source-plan"
PACKED = HERE / "corrino-extended-01-mixed-plan"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    locked.configure()
    pairs_path, stances_path, ids_path = SOURCE / "pairs.csv", SOURCE / "stances.csv", SOURCE / "ids.txt"
    h.require(sha(pairs_path).startswith(PAIR_SHA_PREFIX), "Corrino extended pair input changed")
    with pairs_path.open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with stances_path.open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pairs) == len(stance_rows) == 12, "Expected 12 Corrino extended pairs")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate stance row: {key}")
        h.require(row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"Unexpected Corrino stance: {key}")
        stances[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stances),
              "Corrino extended pair and stance keys differ")
    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=ids_path, pairs=pairs_path, exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=PLAN))
    plan, source_sha = h.read_plan(PLAN)
    h.require(not plan["skipped"], f"Corrino extended rows skipped: {plan['skipped']}")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"Unmatched Corrino extended record: {key}")
            record["subject_stance"] = stances[key]["subject_stance"]
            record["opponent_stance"] = stances[key]["opponent_stance"]
            record["stance_case"] = stances[key]["case"]
            seen.add(key)
    h.require(seen == set(stances), "Missing Corrino extended pairs")
    plan["sha256"] = h.digest(plan)
    h.dump(PLAN / "plan.json", plan)
    m.mixed_plan(PLAN, PACKED)
    mixed, packed_sha = h.read_plan(PACKED)
    records = [r for batch in mixed["batches"] for r in batch["records"]]
    h.require(len(records) == 48 and len(mixed["batches"]) == 1,
              "Expected one 48-round Corrino extended game")
    candidate_setup = h.load(HERE / "corrino-01-candidate-pursuit-seed-880201" / "setup.json")
    h.require(candidate_setup["rules_hash"] == "37089fc4e67837f9",
              "Verified Corrino candidate runtime fingerprint changed")
    h.dump(HERE / "corrino-extended-01-preflight.json", dict(
        status="verified", pairs_sha256=sha(pairs_path), stances_sha256=sha(stances_path),
        ids_sha256=sha(ids_path), source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        pairs=len(stances), rounds=len(records), batches=len(mixed["batches"]),
        rules_hash=candidate_setup["rules_hash"], dll_hash=candidate_setup["dll_hash"]))
    print(f"Corrino extended: {len(stances)} pairs / {len(records)} rounds, "
          f"candidate {candidate_setup['rules_hash']}, plan {packed_sha}")


if __name__ == "__main__":
    main()
