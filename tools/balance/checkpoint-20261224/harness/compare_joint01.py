"""Verify and summarize the matched joint-01 native-order arms."""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "joint-01-baseline-seed-880912"
CAND = HERE / "joint-01-candidate-seed-880912"
OUT = HERE / "joint-01-comparison.json"
PLAN_SHA = "1a5422bc51d40e97eeeb163ea8d5b459bafa32995aca884f04cc7cc8e3706ac3"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    if OUT.exists():
        raise ValueError("Joint comparison already exists; refusing overwrite")
    arms = {}
    for name, folder, rules in (("baseline", BASE, "d9bca9e2fa09800d"),
                                ("candidate", CAND, "974c26731f7ff901")):
        setup = load(folder / "setup.json")
        receipt = load(folder / "receipt.json")
        stance = load(folder / "stance-validation.json")
        rows = load(folder / "actor_receipts.json")
        if receipt["status"] != "ok" or receipt["exit_code"] != 0 or len(rows) != 144:
            raise ValueError(f"{name}: invalid game receipt or actor row count")
        if setup["seed"] != 880912 or setup["plan_sha256"] != PLAN_SHA:
            raise ValueError(f"{name}: seed or plan mismatch")
        if setup["rules_hash"] != rules or setup["dll_hash"] != DLL:
            raise ValueError(f"{name}: runtime fingerprint mismatch")
        if stance["status"] != "verified" or stance["stance_unit_receipts"] != 2240 or stance["end_state_samples"] != 288:
            raise ValueError(f"{name}: incomplete stance or end-state validation")
        if stance["template_sha256"] != "d26796c3b2e89e680626c5b7b1b293d5e300acb1c0155b80c0cc62338476d81a":
            raise ValueError(f"{name}: template mismatch")
        arms[name] = dict(setup=setup, receipt=receipt, rows=rows)

    baseline = arms["baseline"]["rows"]
    candidate = arms["candidate"]["rows"]
    common = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
              "cost", "enemy_cost", "hp", "enemy_hp", "owner_factions", "subject_stance", "opponent_stance")
    for a, b in zip(baseline, candidate):
        if tuple(a[k] for k in common) != tuple(b[k] for k in common):
            raise ValueError(f"Matched fixture mismatch at round {a['result']['round']}")

    pair_rows = defaultdict(list)
    actors = set()
    flips = []
    all_results = []
    for a, b in zip(baseline, candidate):
        key = (a["actor_id"], a["opponent"], a["role"])
        actors.add(a["actor_id"])
        ra, rb = a["result"], b["result"]
        pair_rows[key].append(dict(gap=a["gap"], orientation=a["orientation"],
            subject_spend=a["cost"] * a["count"], opponent_spend=a["enemy_cost"] * a["enemy_count"],
            baseline_outcome=ra["outcome"], candidate_outcome=rb["outcome"],
            baseline_survivors=ra["survived"], candidate_survivors=rb["survived"],
            opponent_baseline_survivors=ra["enemy_survived"], opponent_candidate_survivors=rb["enemy_survived"],
            baseline_hp_pct=ra["hp_pct"], candidate_hp_pct=rb["hp_pct"],
            opponent_baseline_hp_pct=ra["enemy_hp_pct"], opponent_candidate_hp_pct=rb["enemy_hp_pct"],
            baseline_first_hurt=ra["first_hurt"], candidate_first_hurt=rb["first_hurt"],
            opponent_baseline_first_hurt=ra["enemy_first_hurt"], opponent_candidate_first_hurt=rb["enemy_first_hurt"],
            baseline_ticks=ra["ticks"], candidate_ticks=rb["ticks"]))
        if ra["outcome"] != rb["outcome"]:
            flips.append(dict(actor_id=a["actor_id"], opponent=a["opponent"], role=a["role"],
                gap=a["gap"], orientation=a["orientation"], baseline=ra["outcome"], candidate=rb["outcome"],
                baseline_hp_pct=ra["hp_pct"], candidate_hp_pct=rb["hp_pct"],
                opponent_baseline_hp_pct=ra["enemy_hp_pct"], opponent_candidate_hp_pct=rb["enemy_hp_pct"]))
        all_results.append((ra["outcome"], rb["outcome"]))

    pairs = []
    for key, samples in sorted(pair_rows.items()):
        pairs.append(dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(samples),
            baseline_outcomes=dict(Counter(s["baseline_outcome"] for s in samples)),
            candidate_outcomes=dict(Counter(s["candidate_outcome"] for s in samples)),
            changed_rounds=sum(s["baseline_outcome"] != s["candidate_outcome"] for s in samples),
            rounds=samples))
    report = dict(status="validated matched trial; diagnostic only", seed=880912,
        plan_sha256=PLAN_SHA, baseline_rules="d9bca9e2fa09800d", candidate_rules="974c26731f7ff901",
        dll_hash=DLL, baseline_template_sha256=arms["baseline"]["setup"]["map_hashes"]["test.lua"],
        candidate_template_sha256=arms["candidate"]["setup"]["map_hashes"]["test.lua"],
        same_map_lua=(arms["baseline"]["setup"]["map_hashes"]["test.lua"] ==
                      arms["candidate"]["setup"]["map_hashes"]["test.lua"]),
        rounds_per_arm=144, native_stance_unit_receipts_per_arm=2240, end_state_samples_per_arm=288,
        baseline_active_seconds=arms["baseline"]["receipt"]["active_seconds"],
        candidate_active_seconds=arms["candidate"]["receipt"]["active_seconds"],
        actors=sorted(actors), outcome_counts=dict(baseline=dict(Counter(a for a, _ in all_results)),
            candidate=dict(Counter(b for _, b in all_results))),
        flip_count=len(flips), flips=flips, pairs=pairs,
        result_paths={"baseline": str(BASE), "candidate": str(CAND)})
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"joint-01 matched: 144 rounds, {len(pairs)} unique pairs, {len(flips)} outcome flips")


if __name__ == "__main__":
    main()
