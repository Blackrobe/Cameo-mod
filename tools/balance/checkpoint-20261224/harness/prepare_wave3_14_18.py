"""Verify lead Wave 3 14-18 manifests and freeze serial native-order batches."""
import csv
import hashlib
import json
from pathlib import Path

import arena_batch as h
import prepare_wave3_mixed_plans as packer

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage"
OUT = HERE / "wave3-14-18-queue-preflight.json"
SEEDS = {f"wave3-{i:02d}": 880503 + i for i in range(14, 19)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not OUT.exists(), "Wave 3 14-18 queue preflight already exists")
    inputs, records = {}, {}
    actor_ids = set()
    for name, seed in SEEDS.items():
        root = COVERAGE / name
        scope = h.load(root / "scope.json")
        release = h.load(root / "release.json")
        h.require(scope["baseline"] == release["baseline"] == "d9bca9e2fa09800d",
                  f"{name}: unexpected baseline")
        h.require(release.get("prior_pairs") == 0, f"{name}: pair set overlaps an earlier pack")
        h.require(scope["pairs"] == 36 and scope["actors"] == 6, f"{name}: unexpected coverage counts")
        for filename, expected in release["files"].items():
            h.require(sha(root / filename) == expected, f"{name}: release manifest mismatch: {filename}")
        for filename, expected in scope["files"].items():
            h.require(sha(root / filename) == expected, f"{name}: scope manifest mismatch: {filename}")
        with (root / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
            pairs = list(csv.DictReader(f))
        with (root / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
            stances = list(csv.DictReader(f))
        ids = (root / "ids.txt").read_text(encoding="utf-8-sig").splitlines()
        h.require(len(pairs) == len(stances) == 36 and len(set(ids)) == 6,
                  f"{name}: pair/stance/subject count mismatch")
        h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} ==
                  {(r["actor_id"], r["opponent"], r["role"]) for r in stances},
                  f"{name}: pair and stance keys differ")
        h.require(all(r["subject_stance"] == r["opponent_stance"] == "AttackAnything" for r in stances),
                  f"{name}: stock stance proof differs")
        h.require(all(r["actor_id"] in ids for r in pairs), f"{name}: pair subject outside IDs")
        h.require(not any(any(token in (r["actor_id"] + " " + r["opponent"]).lower()
                                   for token in ("apache", "chemicalrocket")) for r in pairs),
                  f"{name}: known persistent-terrain hazard entered the serial map")
        inputs[name] = scope["files"]["pairs.csv"][:12]
        actor_ids.update(ids)
        records[name] = dict(seed=seed, pair_sha256=scope["files"]["pairs.csv"],
            stances_sha256=scope["files"]["stances.csv"], ids_sha256=scope["files"]["ids.txt"],
            subjects=sorted(set(ids)), roles=scope["roles"], focus=scope["focus"], rounds=144,
            status="manifest checked; pending private game")
    packer.INPUTS = inputs
    packer.main()
    for name, row in records.items():
        plan = h.load(HERE / f"{name}-mixed-plan" / "plan.json")
        h.require(len(plan["batches"]) == 1 and len(plan["batches"][0]["records"]) == 144,
                  f"{name}: packed plan is not one 144-round map")
        row["packed_plan_sha256"] = plan["sha256"]
        row["owner_receipt_pairs"] = len(plan["batches"][0]["records"])
    h.dump(OUT, dict(status="prepacked serial stock queue; not launched", scope="native both-AI only",
        runtime="d9bca9e2fa09800d", packs=records,
        launch_policy="One game at a time; run only with driver 1 idle; each runner validates before next pack."))
    print("Wave 3 14-18 manifests verified and packed; seeds 880517-880521")


if __name__ == "__main__":
    main()
