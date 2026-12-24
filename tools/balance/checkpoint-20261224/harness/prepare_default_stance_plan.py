"""Freeze the lead-owned default-stance pair set and exact per-side stance requests."""
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "default-01"
SOURCE = HERE / "default-01-source-plan-v2"
PACKED = HERE / "default-01-mixed-plan-v2"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    locked.configure()
    pairs_path, stances_path = COVERAGE / "pairs.csv", COVERAGE / "stances.csv"
    with pairs_path.open(encoding="utf-8-sig", newline="") as f:
        pair_rows = list(csv.DictReader(f))
    with stances_path.open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pair_rows) == len(stance_rows) == 36, "Expected 36 matching curated pair and stance rows")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate stance control row: {key}")
        h.require(row["subject_stance"] in ("AttackAnything", "Defend"), f"Bad subject stance: {row}")
        h.require(row["opponent_stance"] in ("AttackAnything", "Defend", "fixed"), f"Bad opponent stance: {row}")
        stances[key] = row
    pair_map = {(row["actor_id"], row["opponent"], row["role"]): row for row in pair_rows}
    h.require(set(pair_map) == set(stances), "Pair and stance row keys differ")

    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=COVERAGE / "ids.txt", pairs=pairs_path, exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, checksum = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Default-stance curated rows were skipped: {plan['skipped']}")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"No stance row for planned pair: {key}")
            stance = stances[key]
            pair = pair_map[key]
            h.require(record["case"] == stance["case"], f"Case mismatch for {key}")
            h.require(record["count"] == int(pair["subject_count"])
                      and record["enemy_count"] == int(pair["opponent_count"]),
                      f"Count mismatch for {key}")
            record["subject_stance"] = stance["subject_stance"]
            record["opponent_stance"] = stance["opponent_stance"]
            record["stance_case"] = stance["case"]
            seen.add(key)
    h.require(seen == set(stances), "Stance rows and planned pair set differ")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)

    m.mixed_plan(SOURCE, PACKED)
    mixed, packed_hash = h.read_plan(PACKED)
    records = [r for b in mixed["batches"] for r in b["records"]]
    h.require(len(records) == 144, f"Expected 144 stance rounds, got {len(records)}")
    h.require(len(mixed["batches"]) == 1, "Expected one packed mixed-owner default-stance game")
    fixed = [r for r in records if r["opponent"] == "ts_gdi_powerplant"]
    h.require(len(fixed) == 4 and all(r["enemy_kind"] == "bld" for r in fixed),
              "Four fixed-target rounds are missing or not structural")
    receipt = dict(status="verified", plan_sha256=packed_hash, source_plan_sha256=checksum,
                   pair_csv_sha256=sha(pairs_path), stances_csv_sha256=sha(stances_path),
                   pairs=len(stances), rounds=len(records), fixed_target_rounds=len(fixed),
                   stance_cases={name: sum(1 for r in stances.values() if r["case"] == name)
                                 for name in sorted({r["case"] for r in stances.values()})})
    h.dump(HERE / "default-01-preflight.json", receipt)
    print(f"frozen {len(stances)} stance pairs / {len(records)} rounds in "
          f"{len(mixed['batches'])} game; plan {packed_hash}")


if __name__ == "__main__":
    main()
