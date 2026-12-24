"""Validate the frozen Army/CABAL v2 paired plans without rewriting them."""
from pathlib import Path
import json
import arena_batch as h

HERE = Path(__file__).resolve().parent
BASE = HERE / "army-cabal-01-baseline-plan-v2"
CAND = HERE / "army-cabal-01-candidate-plan-v2"
OUT = HERE / "army-cabal-01-plan-preflight-v2.json"


def main():
    h.require(not OUT.exists(), "Preflight report already exists")
    base, base_sha = h.read_plan(BASE)
    cand, cand_sha = h.read_plan(CAND)
    h.require(len(base["batches"]) == len(cand["batches"]) == 1, "Expected one game per arm")
    a, b = base["batches"][0]["records"], cand["batches"][0]["records"]
    h.require(len(a) == len(b) == 72, "Expected 72 rounds per arm")
    allowed = {"hp", "subject_stance", "stance_case"}
    flips, pairs = [], set()
    for old, new in zip(a, b):
        h.require(old.keys() == new.keys(), "Plan schemas differ")
        for key in old:
            if key not in allowed:
                h.require(old[key] == new[key], f"Unexpected paired-plan difference in {key}")
        h.require(new["hp"] == (36000 if old["actor_id"] == "army_machinegunner" else old["hp"]),
                  "Unexpected candidate HP difference")
        if old["actor_id"] == "cabal_dissolver":
            h.require(old["subject_stance"] == "unavailable" and new["subject_stance"] == "AttackAnything",
                      "Dissolver unavailable getter treatment mismatch")
        else:
            h.require(old["subject_stance"] == new["subject_stance"] == "AttackAnything",
                      "Unexpected subject stance treatment")
        h.require(old["opponent_stance"] == new["opponent_stance"] == "AttackAnything",
                  "Unexpected opponent stance")
        h.require(old["opponent"] != "td_nod_apacheattackhelicopter", "Apache case must remain excluded")
        pairs.add((old["actor_id"], old["opponent"], old["role"]))
        if old["hp"] != new["hp"] or old["subject_stance"] != new["subject_stance"]:
            flips.append(dict(actor_id=old["actor_id"], opponent=old["opponent"],
                              baseline_hp=old["hp"], candidate_hp=new["hp"],
                              baseline_stance=old["subject_stance"], candidate_stance=new["subject_stance"]))
    h.require(len(pairs) == 18, f"Expected 18 unique pairs, found {len(pairs)}")
    h.require(sum(r["actor_id"] == "army_machinegunner" for r in a) == 32, "Expected 8 Army pairs")
    h.require(sum(r["actor_id"] in ("cabal_dissolver", "cabal_rocketcyborg") for r in a) == 40,
              "Expected 10 non-Apache CABAL pairs")
    report = dict(status="verified paired trial plans", seed=880513, pair_count=len(pairs), rounds_per_arm=72,
        army_pairs=8, cabal_pairs=10, apache_pairs_excluded=2,
        baseline_plan_sha256=base_sha, candidate_plan_sha256=cand_sha,
        baseline_rules="d9bca9e2fa09800d", candidate_rules="736e68b19583aa94",
        baseline_dissolver_getter="nil; no HoldFire setter and no native stance synthesized",
        changed_fields=sorted(allowed), planned_field_differences=flips,
        owner_pairs=sorted({tuple(r["owner_factions"]) for r in a}),
        exact_same_fixture_order=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Army/CABAL plan verified: 18 pairs / 72 rounds per arm; baseline getter nil")


if __name__ == "__main__":
    main()
