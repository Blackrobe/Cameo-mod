"""Freeze and verify the joint-01 144-round paired trial plan."""
import csv
import hashlib
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "joint-01"
SOURCE = HERE / "joint-01-source-plan-v2"
PACKED = HERE / "joint-01-mixed-plan-v2"
NORMALIZED = HERE / "joint-01-normalized-pairs-v2.csv"
EXPECTED = {
    "pairs.csv": "fb23cee5fd22fd59cad1177dd32ced4c9cc4a67ee46caf0b54799d977fffe758",
    "stances.csv": "0e4b5f58dbb55345f6e07b556ebbc72a5c5d1ed0af15b312452ec46d4ea9cc89",
    "ids.txt": "fd3d0c78482e4e06fa5b1effc3e06df626b9b70699c7de297c1d10f632d1ab32",
    "matchup.csv": "274e1ac830273d3043e46f9749390b3ad19c594d1d4943af83aeffa1ba1b0ce4",
    "receipt.json": "33dbd2cb573d38747d91b738da9cfe39f7b89b73c33a668b3d0d64b410868e27",
    "resolved.json": "379b6000b53772f895cb1ec6ba66f331b20d588cf5d3a394a7bc40a1dac4c504",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not SOURCE.exists() and not PACKED.exists() and not NORMALIZED.exists(),
              "Joint-01 plan outputs already exist; refusing overwrite")
    for name, expected in EXPECTED.items():
        h.require(sha(COVERAGE / name) == expected, f"Joint-01 input hash mismatch: {name}")

    with (COVERAGE / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        source_rows = list(csv.DictReader(f))
    with (COVERAGE / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    h.require(len(source_rows) == len(stance_rows) == 36, "Expected 36 exact pair and stance rows")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances, f"Duplicate stance case: {key}")
        h.require(row["case"] == "both_ai" and row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"Joint-01 requires native both-AI stance: {key}")
        stances[key] = row

    normalized_rows, role_map = [], {}
    for row in source_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key in stances, f"Missing stance row: {key}")
        # arena_batch's curated interface reserves only intended/counter/peer.
        # Keep the source control label in role_map and restore it in the frozen plan.
        normalized_role = "peer" if row["role"] == "control" else row["role"]
        normalized = dict(row, role=normalized_role)
        normalized_key = (row["actor_id"], row["opponent"], normalized_role)
        h.require(normalized_key not in role_map, f"Pair role normalization collision: {normalized_key}")
        role_map[normalized_key] = row["role"]
        normalized_rows.append(normalized)

    with NORMALIZED.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(source_rows[0]))
        writer.writeheader()
        writer.writerows(normalized_rows)

    import mixed_locked_runner as locked
    locked.configure()
    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=COVERAGE / "ids.txt", pairs=NORMALIZED, exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, _ = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Unexpected skipped joint-01 rows: {plan['skipped']}")
    records = []
    seen = set()
    round_counts = Counter()
    for batch in plan["batches"]:
        for record in batch["records"]:
            normalized_key = (record["actor_id"], record["opponent"], record["role"])
            h.require(normalized_key in role_map, f"Unplanned record: {normalized_key}")
            original_role = role_map[normalized_key]
            key = (record["actor_id"], record["opponent"], original_role)
            h.require(key in stances, f"Unexpected plan pair: {key}")
            stance = stances[key]
            record["role"] = original_role
            record["subject_stance"] = stance["subject_stance"]
            record["opponent_stance"] = stance["opponent_stance"]
            record["stance_case"] = stance["case"]
            seen.add(key)
            round_counts[key] += 1
            records.append(record)
    h.require(seen == set(stances), "Frozen plan does not contain each curated pair exactly once")
    h.require(all(round_counts[key] == 4 for key in stances), "Each pair must contain four orientation/gap rounds")
    h.require(len(records) == 144, f"Expected 144 source rounds, found {len(records)}")
    plan["source_inputs"] = {name: sha(COVERAGE / name) for name in EXPECTED}
    plan["source_pairs_sha256"] = sha(COVERAGE / "pairs.csv")
    plan["source_stances_sha256"] = sha(COVERAGE / "stances.csv")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)

    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    h.require(len(packed["batches"]) == 1 and len(packed["batches"][0]["records"]) == 144,
              "Joint-01 did not fit the required single owner-locked 144-round game")
    for batch in packed["batches"]:
        for record in batch["records"]:
            h.require(record["subject_stance"] == record["opponent_stance"] == "AttackAnything",
                      "Packed plan contains a non-native stance")
            h.require(len(record["owner_factions"]) == 2, "Missing exact owner pair")
    report = dict(status="verified", source_pairs=36, rounds=144,
        source_plan_sha256=sha(SOURCE / "plan.json"), packed_plan_sha256=packed_sha,
        source_pairs_sha256=sha(COVERAGE / "pairs.csv"), source_stances_sha256=sha(COVERAGE / "stances.csv"),
        source_ids_sha256=sha(COVERAGE / "ids.txt"), seed=880912,
        batches=len(packed["batches"]), owner_pairs=sorted({tuple(r["owner_factions"])
            for r in packed["batches"][0]["records"]}),
        native_stance="AttackAnything on both sides", control_role="preserved in plan and receipts")
    h.dump(HERE / "joint-01-plan-preflight-v2.json", report)
    print(f"joint-01: 36 exact pairs / 144 rounds / 1 game; packed plan {packed_sha}")


if __name__ == "__main__":
    main()
