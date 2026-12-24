"""Verify the matched TD Scout A/B and export keyed outcomes with explicit exclusions."""
import csv
import json
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
BASE = HERE / "td-scout-01-baseline-seed-880401"
CAND = HERE / "td-scout-01-candidate-seed-880401"
PLAN = HERE / "td-scout-01-mixed-plan"
OUT_CSV = HERE / "td-scout-01-summary.csv"
OUT_JSON = HERE / "td-scout-01-comparison.json"
SEED = 880401


def main():
    baseline, candidate = (h.load(path / "setup.json") for path in (BASE, CAND))
    h.require(baseline["plan_sha256"] == candidate["plan_sha256"], "A/B plan mismatch")
    h.require(baseline["seed"] == candidate["seed"] == SEED, "A/B seed mismatch")
    h.require(baseline["fixtures_sha256"] == candidate["fixtures_sha256"], "A/B fixture mismatch")
    h.require(baseline["factions"] == candidate["factions"], "A/B faction owners mismatch")
    h.require(baseline["map_hashes"] == candidate["map_hashes"], "A/B map mismatch")
    h.require(baseline["rules_hash"] != candidate["rules_hash"], "Candidate rules hash did not change")
    h.require(baseline["dll_hash"] == candidate["dll_hash"], "A/B engine DLL mismatch")
    staged = h.load(HERE / "td-scout-01-candidate-runtime.json")
    h.require(candidate["rules_hash"] == staged["rules_hash"] and
              candidate["dll_hash"] == staged["dll_hash"], "Candidate runtime differs from staged manifest")

    plan, plan_sha = h.read_plan(PLAN)
    records = plan["batches"][0]["records"]
    before = h.load(BASE / "actor_receipts.json")
    after = h.load(CAND / "actor_receipts.json")
    h.require(len(records) == len(before) == len(after) == 144, "A/B round count mismatch")
    fields = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
              "owner_factions")
    h.require([tuple(r[k] for k in fields) for r in before] ==
              [tuple(r[k] for k in fields) for r in after], "A/B actor or fixture order mismatch")

    fieldnames = ["round", "pair", "actor_id", "opponent", "role", "owner_factions", "count",
                  "enemy_count", "gap", "orientation", "evidence", "exclusion_reason",
                  "baseline_outcome", "candidate_outcome", "baseline_hp", "candidate_hp",
                  "baseline_enemy_hp", "candidate_enemy_hp", "baseline_ticks", "candidate_ticks",
                  "baseline_first_loss", "candidate_first_loss", "baseline_enemy_first_loss",
                  "candidate_enemy_first_loss"]
    output = []
    included, excluded, changed, flips = [], [], 0, []
    for index, (meta, a, b) in enumerate(zip(records, before, after), 1):
        ra, rb = a["result"], b["result"]
        passive = "futuretech_missiledroid" in (meta["actor_id"], meta["opponent"])
        row = dict(
            round=index, pair=(index - 1) // 4 + 1, actor_id=meta["actor_id"], opponent=meta["opponent"],
            role=meta["role"], owner_factions="|".join(meta["owner_factions"]), count=meta["count"],
            enemy_count=meta["enemy_count"], gap=meta["gap"], orientation=meta["orientation"],
            evidence="excluded" if passive else "included",
            exclusion_reason="FutureTech missile droid lacks powered Robot Control Center; passive Flak negative only" if passive else "",
            baseline_outcome=ra["outcome"], candidate_outcome=rb["outcome"],
            baseline_hp=ra["hp"], candidate_hp=rb["hp"], baseline_enemy_hp=ra["enemy_hp"],
            candidate_enemy_hp=rb["enemy_hp"], baseline_ticks=ra["ticks"], candidate_ticks=rb["ticks"],
            baseline_first_loss=ra["first_loss"], candidate_first_loss=rb["first_loss"],
            baseline_enemy_first_loss=ra["enemy_first_loss"], candidate_enemy_first_loss=rb["enemy_first_loss"])
        output.append(row)
        if passive:
            excluded.append(row)
            continue
        included.append(row)
        changed += ra != rb
        if ra["outcome"] != rb["outcome"]:
            flips.append(dict(round=index, actor_id=meta["actor_id"], opponent=meta["opponent"],
                              role=meta["role"], gap=meta["gap"], orientation=meta["orientation"],
                              baseline=ra["outcome"], candidate=rb["outcome"]))

    h.require(len(included) == 136 and len(excluded) == 8, "Unexpected passive-control exclusion count")
    with OUT_CSV.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output)
    report = dict(status="matched", seed=SEED, plan_sha256=plan_sha,
        fixtures_sha256=baseline["fixtures_sha256"], baseline_rules_hash=baseline["rules_hash"],
        candidate_rules_hash=candidate["rules_hash"], dll_hash=baseline["dll_hash"],
        rounds=len(output), included_rounds=len(included), excluded_rounds=len(excluded),
        excluded_pairs=sorted({(r["actor_id"], r["opponent"], r["role"]) for r in excluded}),
        changed_result_rows=changed, outcome_flip_rows=flips,
        baseline_wins=sum(r["baseline_outcome"] == "won" for r in included),
        candidate_wins=sum(r["candidate_outcome"] == "won" for r in included),
        baseline_timeouts=sum(r["baseline_outcome"] == "timeout" for r in included),
        candidate_timeouts=sum(r["candidate_outcome"] == "timeout" for r in included),
        summary_csv=str(OUT_CSV))
    h.dump(OUT_JSON, report)
    print(f"matched TD Scout A/B: {len(included)} evidence rounds, {len(excluded)} passive-control exclusions, "
          f"{changed} changed result rows, {len(flips)} outcome flips; {OUT_JSON}")


if __name__ == "__main__":
    main()
