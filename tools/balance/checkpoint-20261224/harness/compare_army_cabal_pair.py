"""Validate and summarize the matched Army-03 + CABAL-02 trial arms."""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "army-cabal-01-baseline-v2-seed-880513"
CAND = HERE / "army-cabal-01-candidate-v2-seed-880513"
OUT = HERE / "army-cabal-01-comparison-v2.json"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
TEMPLATE = "db604117435a3729529c034d67ab131216f90e9f392440be38e36ece1e190e1f"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    if OUT.exists():
        raise ValueError("Army/CABAL comparison already exists; refusing overwrite")
    preflight = load(HERE / "army-cabal-01-plan-preflight-v2.json")
    arms = {}
    for name, folder, rules in (("baseline", BASE, "d9bca9e2fa09800d"),
                                ("candidate", CAND, "736e68b19583aa94")):
        setup = load(folder / "setup.json")
        receipt = load(folder / "receipt.json")
        stance = load(folder / "stance-validation.json")
        rows = load(folder / "actor_receipts.json")
        if receipt["status"] != "ok" or receipt["exit_code"] != 0 or len(rows) != 72:
            raise ValueError(f"{name}: invalid game receipt or row count")
        if setup["seed"] != 880513 or setup["rules_hash"] != rules or setup["dll_hash"] != DLL:
            raise ValueError(f"{name}: seed/runtime fingerprint mismatch")
        if setup["plan_sha256"] != preflight[f"{name}_plan_sha256"]:
            raise ValueError(f"{name}: plan checksum mismatch")
        if stance["template_sha256"] != TEMPLATE or stance["status"] != "verified" or stance["end_state_samples"] < 72:
            raise ValueError(f"{name}: stance/template/end-state validation incomplete")
        log_path = Path(receipt["support"]) / "Logs" / "lua.log"
        log = log_path.read_text(encoding="utf-8-sig").splitlines()
        if sum(line.startswith("BATCH_END ") for line in log) != 72:
            raise ValueError(f"{name}: missing per-round end receipts")
        if sum(line.startswith("BATCH_CLEAN ") for line in log) != 73:
            raise ValueError(f"{name}: cleanup boundary receipts mismatch")
        if sum(line.startswith("OWNER_OK ") for line in log) != 72:
            raise ValueError(f"{name}: owner receipts mismatch")
        arms[name] = dict(setup=setup, receipt=receipt, stance=stance, rows=rows)

    base = arms["baseline"]["rows"]
    cand = arms["candidate"]["rows"]
    common = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
              "cost", "enemy_cost", "owner_factions", "enemy_hp", "opponent_stance")
    pair_rows = defaultdict(list)
    flips = []
    for a, b in zip(base, cand):
        if tuple(a[k] for k in common) != tuple(b[k] for k in common):
            raise ValueError(f"Fixture/order mismatch at round {a['result']['round']}")
        if b["hp"] != (36000 if a["actor_id"] == "army_machinegunner" else a["hp"]):
            raise ValueError(f"Unexpected subject HP at round {a['result']['round']}")
        if a["actor_id"] == "cabal_dissolver":
            if a["subject_stance"] != "unavailable" or b["subject_stance"] != "AttackAnything":
                raise ValueError("Dissolver getter treatment mismatch")
        elif a["subject_stance"] != "AttackAnything" or b["subject_stance"] != "AttackAnything":
            raise ValueError(f"Unexpected stance change at round {a['result']['round']}")
        key = (a["actor_id"], a["opponent"], a["role"])
        ra, rb = a["result"], b["result"]
        record = dict(gap=a["gap"], orientation=a["orientation"],
            baseline_outcome=ra["outcome"], candidate_outcome=rb["outcome"],
            baseline_survivors=ra["survived"], candidate_survivors=rb["survived"],
            opponent_baseline_survivors=ra["enemy_survived"], opponent_candidate_survivors=rb["enemy_survived"],
            baseline_hp_pct=ra["hp_pct"], candidate_hp_pct=rb["hp_pct"],
            opponent_baseline_hp_pct=ra["enemy_hp_pct"], opponent_candidate_hp_pct=rb["enemy_hp_pct"],
            baseline_first_hurt=ra["first_hurt"], candidate_first_hurt=rb["first_hurt"],
            opponent_baseline_first_hurt=ra["enemy_first_hurt"], opponent_candidate_first_hurt=rb["enemy_first_hurt"],
            baseline_ticks=ra["ticks"], candidate_ticks=rb["ticks"])
        pair_rows[key].append(record)
        if ra["outcome"] != rb["outcome"]:
            flips.append(dict(actor_id=a["actor_id"], opponent=a["opponent"], role=a["role"], **record))

    base_map, cand_map = arms["baseline"]["setup"]["map_hashes"], arms["candidate"]["setup"]["map_hashes"]
    if set(base_map) != set(cand_map):
        raise ValueError("Map file inventories differ")
    if any(base_map[key] != cand_map[key] for key in base_map if key != "test.lua"):
        raise ValueError("Owner map or physical map content differs")
    if base_map["test.lua"] == cand_map["test.lua"]:
        raise ValueError("Expected rendered stance field difference in test.lua")

    pairs = [dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(samples),
        baseline_outcomes=dict(Counter(s["baseline_outcome"] for s in samples)),
        candidate_outcomes=dict(Counter(s["candidate_outcome"] for s in samples)),
        changed_rounds=sum(s["baseline_outcome"] != s["candidate_outcome"] for s in samples),
        rounds=samples) for key, samples in sorted(pair_rows.items())]
    report = dict(status="validated matched trial; diagnostic only", seed=880513,
        baseline_rules="d9bca9e2fa09800d", candidate_rules="736e68b19583aa94", dll_hash=DLL,
        baseline_plan_sha256=preflight["baseline_plan_sha256"], candidate_plan_sha256=preflight["candidate_plan_sha256"],
        template_sha256=TEMPLATE, baseline_rendered_test_lua_sha256=base_map["test.lua"],
        candidate_rendered_test_lua_sha256=cand_map["test.lua"], same_map_except_stance_fixture=True,
        rounds_per_arm=72, unique_pairs=18, baseline_unavailable_getter_receipts=arms["baseline"]["stance"]["unavailable_stance_receipts"],
        baseline_normal_stance_receipts=arms["baseline"]["stance"]["stance_unit_receipts"],
        candidate_normal_stance_receipts=arms["candidate"]["stance"]["stance_unit_receipts"],
        candidate_unavailable_getter_receipts=arms["candidate"]["stance"]["unavailable_stance_receipts"],
        baseline_active_seconds=arms["baseline"]["receipt"]["active_seconds"],
        candidate_active_seconds=arms["candidate"]["receipt"]["active_seconds"],
        baseline_outcomes=dict(Counter(r["result"]["outcome"] for r in base)),
        candidate_outcomes=dict(Counter(r["result"]["outcome"] for r in cand)),
        outcome_flip_count=len(flips), flips=flips, pairs=pairs,
        result_paths={"baseline": str(BASE), "candidate": str(CAND)})
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Army/CABAL matched: 72 rounds / 18 unique pairs / {len(flips)} flips")


if __name__ == "__main__":
    main()
