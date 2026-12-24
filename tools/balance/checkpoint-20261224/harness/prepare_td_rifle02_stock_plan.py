"""Freeze the TD Rifle 02 stock pairs as one owner-locked native-order game."""
import csv
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "td-rifle-02"
SOURCE = HERE / "td-rifle-02-stock-source-plan"
PACKED = HERE / "td-rifle-02-stock-mixed-plan"
EXPECTED_PAIRS = "7cdcfeaae3d8"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    locked.configure()
    pairs_path = COVERAGE / "pairs.csv"
    stances_path = COVERAGE / "stances.csv"
    ids_path = COVERAGE / "ids.txt"
    h.require(sha(pairs_path).startswith(EXPECTED_PAIRS), "Unexpected TD Rifle 02 pair input")
    with pairs_path.open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with stances_path.open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pairs) == len(stance_rows) == 12, "Expected 12 TD Rifle 02 pair and stance rows")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate TD Rifle 02 stance row: {key}")
        h.require(row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"TD Rifle 02 stock arm is not native order: {key}")
        stances[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stances),
              "TD Rifle 02 pair/stance keys differ")
    normalized_pairs = []
    original_roles = {}
    for row in pairs:
        normalized = dict(row)
        key = (row["actor_id"], row["opponent"], row["role"])
        if row["role"] == "control":
            normalized["role"] = "peer"
            original_roles[(row["actor_id"], row["opponent"], "peer")] = "control"
        normalized_pairs.append(normalized)
    with tempfile.TemporaryDirectory(prefix="td-rifle02-plan-", dir=str(HERE)) as temp:
        normalized_path = Path(temp) / "pairs.csv"
        with normalized_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(normalized_pairs[0]))
            writer.writeheader()
            writer.writerows(normalized_pairs)
        h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
            ids_file=ids_path, pairs=normalized_path, exclude_runs=None,
            roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, source_sha = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"TD Rifle 02 pairs skipped: {plan['skipped']}")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            normalized_key = (record["actor_id"], record["opponent"], record["role"])
            if normalized_key in original_roles:
                record["role"] = original_roles[normalized_key]
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"Unmatched TD Rifle 02 record: {key}")
            record["subject_stance"] = record["opponent_stance"] = "AttackAnything"
            record["stance_case"] = stances[key]["case"]
            seen.add(key)
    h.require(seen == set(stances), "TD Rifle 02 plan omits curated pairs")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)
    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    records = [r for b in packed["batches"] for r in b["records"]]
    h.require(len(records) == 48 and len(packed["batches"]) == 1,
              "TD Rifle 02 must be one 48-round game")
    h.dump(HERE / "td-rifle-02-stock-preflight.json", dict(
        status="verified stock control", pairs_sha256=sha(pairs_path), stances_sha256=sha(stances_path),
        ids_sha256=sha(ids_path), source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        pairs=len(stances), subjects=len({key[0] for key in stances}), rounds=len(records),
        stance="AttackAnything both sides"))
    print(f"TD Rifle 02 stock frozen: 12 pairs, {len(records)} rounds, plan {packed_sha}")


if __name__ == "__main__":
    main()
