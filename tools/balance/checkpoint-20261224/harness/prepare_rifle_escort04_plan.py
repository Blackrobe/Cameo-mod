"""Freeze the approved rifle-escort-04 pair set as one native-order batch."""
import csv
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "rifle-escort-04"
SOURCE = HERE / "rifle-escort-04-source-plan"
PACKED = HERE / "rifle-escort-04-mixed-plan"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not SOURCE.exists() and not PACKED.exists(), "Rifle escort plan output already exists")
    locked.configure()
    manifest = json.loads((COVERAGE / "order.json").read_text(encoding="utf-8-sig"))
    for name, expected in manifest["files"].items():
        h.require(sha(COVERAGE / name) == expected, f"Frozen rifle-escort input changed: {name}")
    pairs_path, stances_path, ids_path = (COVERAGE / name for name in ("pairs.csv", "stances.csv", "ids.txt"))
    with pairs_path.open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with stances_path.open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pairs) == len(stance_rows) == 36, "Expected 36 rifle-escort pairs and stance rows")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate rifle-escort stance row: {key}")
        h.require(row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"Rifle-escort native-order pack has a non-native stance: {key}")
        stances[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stances),
              "Rifle-escort pair/stance keys differ")

    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=ids_path, pairs=pairs_path, exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, source_sha = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Rifle-escort pairs skipped: {plan['skipped']}")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"Unmatched rifle-escort record: {key}")
            row = stances[key]
            record["subject_stance"] = row["subject_stance"]
            record["opponent_stance"] = row["opponent_stance"]
            record["stance_case"] = row["case"]
            seen.add(key)
    h.require(seen == set(stances), "Rifle-escort source plan omits curated pairs")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)
    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    h.require(len(packed["batches"]) == 1 and len(packed["batches"][0]["records"]) == 144,
              "Rifle-escort must be one 144-round game")
    records = packed["batches"][0]["records"]
    h.require(all(r["subject_stance"] == r["opponent_stance"] == "AttackAnything" for r in records),
              "Rifle-escort native-order plan changed while packing")
    h.dump(HERE / "rifle-escort-04-preflight.json", dict(
        status="verified paired native-order plan", pairs_sha256=sha(pairs_path),
        stances_sha256=sha(stances_path), ids_sha256=sha(ids_path),
        source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        pairs=len(stances), subjects=len({key[0] for key in stances}), rounds=len(records),
        cap_ticks=1250, stance="AttackAnything both sides", seed=880916,
        native_crosscheck_sha256=sha(HERE.parent / "foreman" / "rifle-escort-04-native-crosscheck.json")))
    print(f"Rifle-escort-04 frozen: 36 pairs, 144 rounds, plan {packed_sha}")


if __name__ == "__main__":
    main()
