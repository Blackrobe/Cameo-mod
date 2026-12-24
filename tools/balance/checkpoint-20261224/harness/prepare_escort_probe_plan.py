"""Freeze the escort probe as one owner-locked, native-order 144-round stock game."""
import csv
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "escort-probe-01"
SOURCE = HERE / "escort-probe-01-source-plan"
PACKED = HERE / "escort-probe-01-stock-mixed-plan"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    locked.configure()
    manifest = json.loads((COVERAGE / "order.json").read_text(encoding="utf-8-sig"))
    for name, expected in manifest["files"].items():
        h.require(sha(COVERAGE / name) == expected, f"Frozen escort input changed: {name}")
    with (COVERAGE / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with (COVERAGE / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pairs) == len(stance_rows) == 36, "Expected 36 escort pairs and stance rows")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate escort stance row: {key}")
        h.require(row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"Escort stock pack is not native order: {key}")
        stances[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stances),
              "Escort pair/stance keys differ")
    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=COVERAGE / "ids.txt", pairs=COVERAGE / "pairs.csv", exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, source_sha = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Escort pairs skipped: {plan['skipped']}")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"Unmatched escort record: {key}")
            record["subject_stance"] = record["opponent_stance"] = "AttackAnything"
            record["stance_case"] = stances[key]["case"]
            seen.add(key)
    h.require(seen == set(stances), "Escort source plan omits curated pairs")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)
    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    records = [r for b in packed["batches"] for r in b["records"]]
    h.require(len(records) == 144 and len(packed["batches"]) == 1,
              "Escort stock must be one 144-round game")
    h.dump(HERE / "escort-probe-01-stock-preflight.json", dict(
        status="verified stock control", pairs_sha256=sha(COVERAGE / "pairs.csv"),
        stances_sha256=sha(COVERAGE / "stances.csv"), ids_sha256=sha(COVERAGE / "ids.txt"),
        source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        pairs=len(stances), subjects=len({key[0] for key in stances}), rounds=len(records),
        stance="AttackAnything both sides", seed=880901))
    print(f"Escort stock frozen: 36 pairs, {len(records)} rounds, plan {packed_sha}")


if __name__ == "__main__":
    main()
