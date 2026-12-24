"""Freeze and verify the joint-02 144-round native-order plan."""
import csv
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "joint-02"
FOREMAN = HERE.parent / "foreman" / "joint-02-native-crosscheck.json"
SOURCE = HERE / "joint-02-source-plan"
PACKED = HERE / "joint-02-mixed-plan"
SEED = 880912
EXPECTED = {
    "pairs.csv": "7b9e3c01371665a0019a18da95a21aa474abee268bd2ea88c97a56db8dd86ccf",
    "stances.csv": "5400166bf5c721ee51a0067d4e915b445d36a46d2a06528c6a4057a24fd87c84",
    "ids.txt": "be788e6e7abb31d73cbfed7c990181c07f31d7391a0bdc19f19a772cc4aa5615",
    "matchup.csv": "21e67be2ee650aaa69d3f27df9eeed33c574781c232d84d278c95126a6bc875f",
    "masks.csv": "cd3b181a5c1ddbf959e411e00c83f6a7a5921b4ae5613dce41da7c10c6d6b8dc",
    "receipt.json": "2c2e2bf5bc5117a8b2333648f4c79b416db25bed408ed54552978937e5899e49",
    "resolved.json": "642aef3ac8ef695a8bf3b791237867dd194eca6d6e1441d2a59b0d837ba17319",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not SOURCE.exists() and not PACKED.exists(), "Joint-02 plan outputs already exist")
    h.require(sha(FOREMAN).startswith("7de63e0a5d06"), "Foreman native crosscheck hash changed")
    for name, expected in EXPECTED.items():
        h.require(sha(COVERAGE / name) == expected, f"Joint-02 input hash mismatch: {name}")
    order = json.loads((COVERAGE / "order.json").read_text(encoding="utf-8-sig"))
    h.require(order["arm"] == "joint-02" and len(order["files"]) == 8,
              "Joint-02 order scope mismatch")

    with (COVERAGE / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with (COVERAGE / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(pairs) == len(stance_rows) == 36, "Expected 36 pair and stance rows")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate native stance case: {key}")
        h.require(row["case"] == "both_ai" and row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"Joint-02 requires native both-AI stance: {key}")
        stances[key] = row

    locked.configure()
    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=COVERAGE / "ids.txt", pairs=COVERAGE / "pairs.csv", exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, _ = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Unexpected skipped joint-02 pairs: {plan['skipped']}")
    round_counts, seen = {}, set()
    records = []
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances, f"Unexpected joint-02 pair: {key}")
            stance = stances[key]
            record["subject_stance"] = stance["subject_stance"]
            record["opponent_stance"] = stance["opponent_stance"]
            record["stance_case"] = stance["case"]
            seen.add(key)
            round_counts[key] = round_counts.get(key, 0) + 1
            records.append(record)
    h.require(seen == set(stances) and all(round_counts[k] == 4 for k in stances),
              "Every selected pair must have all four exact starts")
    h.require(len(records) == 144, f"Expected 144 source rounds, found {len(records)}")
    plan["source_files"] = {name: sha(COVERAGE / name) for name in EXPECTED}
    plan["native_crosscheck_sha256"] = sha(FOREMAN)
    plan["seed"] = SEED
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)
    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    h.require(len(packed["batches"]) == 1 and len(packed["batches"][0]["records"]) == 144,
              "Joint-02 must fit one owner-locked game")
    for record in packed["batches"][0]["records"]:
        h.require(record["subject_stance"] == record["opponent_stance"] == "AttackAnything",
                  "Packed joint-02 contains a non-native stance")
    report = dict(status="verified joint-02 plan", seed=SEED, pair_count=36, rounds=144,
        source_plan_sha256=sha(SOURCE / "plan.json"), packed_plan_sha256=packed_sha,
        pairs_sha256=sha(COVERAGE / "pairs.csv"), stances_sha256=sha(COVERAGE / "stances.csv"),
        ids_sha256=sha(COVERAGE / "ids.txt"), masks_sha256=sha(COVERAGE / "masks.csv"),
        native_crosscheck_sha256=sha(FOREMAN), owner_pairs=sorted({tuple(r["owner_factions"])
            for r in packed["batches"][0]["records"]}),
        all_orders="AttackAnything both sides", groups=sorted({r["actor_id"] for r in records}))
    h.dump(HERE / "joint-02-plan-preflight.json", report)
    print(f"joint-02: 36 exact pairs / 144 rounds / 1 game; plan {packed_sha}")


if __name__ == "__main__":
    main()
