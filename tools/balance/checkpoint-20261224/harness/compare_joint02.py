"""Verify and summarize the matched joint-02 native-order arms."""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "joint-02-baseline-seed-880912"
CAND = HERE / "joint-02-candidate-seed-880912"
OUT = HERE / "joint-02-comparison.json"
PLAN_SHA = "7c3ea4058f84be9d3956cbbc43c57d36ee93653478be61ca8d09c443027c9b74"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
TEMPLATE = "d26796c3b2e89e680626c5b7b1b293d5e300acb1c0155b80c0cc62338476d81a"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    if OUT.exists():
        raise ValueError("Joint-02 comparison already exists; refusing overwrite")
    arms = {}
    for name, folder, rules in (("baseline", BASE, "d9bca9e2fa09800d"),
                                ("candidate", CAND, "3557de8cce9089a3")):
        setup = load(folder / "setup.json")
        receipt = load(folder / "receipt.json")
        stance = load(folder / "stance-validation.json")
        rows = load(folder / "actor_receipts.json")
        if receipt["status"] != "ok" or receipt["exit_code"] != 0 or len(rows) != 144:
            raise ValueError(f"{name}: invalid run receipt or round count")
        if setup["seed"] != 880912 or setup["plan_sha256"] != PLAN_SHA:
            raise ValueError(f"{name}: seed or plan mismatch")
        if setup["rules_hash"] != rules or setup["dll_hash"] != DLL:
            raise ValueError(f"{name}: runtime fingerprint mismatch")
        if stance["status"] != "verified" or stance["stance_unit_receipts"] != 2348 or stance["end_state_samples"] != 288:
            raise ValueError(f"{name}: native stance or trace validation incomplete")
        if stance["template_sha256"] != TEMPLATE:
            raise ValueError(f"{name}: template mismatch")
        log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig").splitlines()
        for prefix, expected in (("BATCH_END ", 144), ("BATCH_CLEAN ", 145), ("OWNER_OK ", 144)):
            if sum(line.startswith(prefix) for line in log) != expected:
                raise ValueError(f"{name}: {prefix.strip()} receipt count mismatch")
        arms[name] = dict(setup=setup, receipt=receipt, rows=rows)

    baseline = arms["baseline"]["rows"]
    candidate = arms["candidate"]["rows"]
    common = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
              "cost", "enemy_cost", "hp", "enemy_hp", "owner_factions", "subject_stance", "opponent_stance")
    pair_rows = defaultdict(list)
    flips = []
    actors = set()
    for a, b in zip(baseline, candidate):
        if tuple(a[k] for k in common) != tuple(b[k] for k in common):
            raise ValueError(f"Matched fixture mismatch at round {a['result']['round']}")
        if a["subject_stance"] != b["subject_stance"] or a["opponent_stance"] != b["opponent_stance"]:
            raise ValueError(f"Native stance differs at round {a['result']['round']}")
        key = (a["actor_id"], a["opponent"], a["role"])
        actors.add(a["actor_id"])
        ra, rb = a["result"], b["result"]
        sample = dict(gap=a["gap"], orientation=a["orientation"],
            subject_spend=a["cost"] * a["count"], opponent_spend=a["enemy_cost"] * a["enemy_count"],
            baseline_outcome=ra["outcome"], candidate_outcome=rb["outcome"],
            baseline_survivors=ra["survived"], candidate_survivors=rb["survived"],
            opponent_baseline_survivors=ra["enemy_survived"], opponent_candidate_survivors=rb["enemy_survived"],
            baseline_hp_pct=ra["hp_pct"], candidate_hp_pct=rb["hp_pct"],
            opponent_baseline_hp_pct=ra["enemy_hp_pct"], opponent_candidate_hp_pct=rb["enemy_hp_pct"],
            baseline_first_hurt=ra["first_hurt"], candidate_first_hurt=rb["first_hurt"],
            opponent_baseline_first_hurt=ra["enemy_first_hurt"], opponent_candidate_first_hurt=rb["enemy_first_hurt"],
            baseline_ticks=ra["ticks"], candidate_ticks=rb["ticks"])
        pair_rows[key].append(sample)
        if ra["outcome"] != rb["outcome"]:
            flips.append(dict(actor_id=a["actor_id"], opponent=a["opponent"], role=a["role"], **sample))

    base_map, cand_map = arms["baseline"]["setup"]["map_hashes"], arms["candidate"]["setup"]["map_hashes"]
    if set(base_map) != set(cand_map) or any(base_map[k] != cand_map[k] for k in base_map if k != "test.lua"):
        raise ValueError("Map assets or owner map changed between arms")
    if base_map["test.lua"] != cand_map["test.lua"]:
        raise ValueError("Native-order rendered Lua changed between arms")
    pairs = [dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(samples),
        baseline_outcomes=dict(Counter(s["baseline_outcome"] for s in samples)),
        candidate_outcomes=dict(Counter(s["candidate_outcome"] for s in samples)),
        changed_rounds=sum(s["baseline_outcome"] != s["candidate_outcome"] for s in samples),
        rounds=samples) for key, samples in sorted(pair_rows.items())]
    report = dict(status="validated matched trial; diagnostic only", seed=880912,
        plan_sha256=PLAN_SHA, baseline_rules="d9bca9e2fa09800d", candidate_rules="3557de8cce9089a3",
        dll_hash=DLL, template_sha256=TEMPLATE, rendered_test_lua_sha256=base_map["test.lua"],
        rounds_per_arm=144, native_stance_unit_receipts_per_arm=2348, end_state_samples_per_arm=288,
        baseline_active_seconds=arms["baseline"]["receipt"]["active_seconds"],
        candidate_active_seconds=arms["candidate"]["receipt"]["active_seconds"],
        actors=sorted(actors), outcome_counts=dict(baseline=dict(Counter(a["result"]["outcome"] for a in baseline)),
            candidate=dict(Counter(b["result"]["outcome"] for b in candidate))),
        outcome_flip_count=len(flips), flips=flips, pairs=pairs,
        changed_primaries=["td_gdi_minigunner", "td_nod_minigunner", "tkm_technical", "ts_nod_attackbuggy"],
        passive_controls=["army_bazooka", "scrin_gun_walker", "ts_gdi_lightinfantry", "tkm_rocketeer"],
        result_paths={"baseline": str(BASE), "candidate": str(CAND)})
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"joint-02 matched: 144 rounds, 36 pairs, {len(flips)} outcome flips")


if __name__ == "__main__":
    main()
