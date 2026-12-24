"""Validate and summarize the matched rifle-escort-04 native-order arms."""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOCK = HERE / "rifle-escort-04-stock-seed-880916"
CAND = HERE / "rifle-escort-04-candidate-seed-880916"
OUT = HERE / "rifle-escort-04-comparison.json"
PLAN_SHA = "a83059e67c87800e038e39f4f522159c9018beb5cf6526186980a422eed278a9"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    if OUT.exists():
        raise ValueError("Comparison already exists; refusing overwrite")
    arms = {}
    for name, root, rules in (("stock", STOCK, "d9bca9e2fa09800d"),
                              ("candidate", CAND, "cdd205a38774b678")):
        setup = load(root / "setup.json")
        receipt = load(root / "receipt.json")
        stance = load(root / "stance-validation.json")
        rows = load(root / "actor_receipts.json")
        if receipt["status"] != "ok" or receipt["exit_code"] != 0 or len(rows) != 144:
            raise ValueError(f"{name}: failed receipt or wrong round count")
        if setup["seed"] != 880916 or setup["plan_sha256"] != PLAN_SHA:
            raise ValueError(f"{name}: seed or plan mismatch")
        if setup["rules_hash"] != rules or setup["dll_hash"] != DLL:
            raise ValueError(f"{name}: runtime fingerprint mismatch")
        if stance["status"] != "verified" or stance["plan_sha256"] != PLAN_SHA or stance["seed"] != 880916:
            raise ValueError(f"{name}: stance receipt does not match run")
        if stance["native_applied_unit_receipts"] <= 0 or stance["end_state_samples"] != 288:
            raise ValueError(f"{name}: incomplete stance or end-state receipts")
        log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig").splitlines()
        for prefix, expected in (("BATCH_END ", 144), ("BATCH_CLEAN ", 145), ("OWNER_OK ", 144)):
            if sum(line.startswith(prefix) for line in log) != expected:
                raise ValueError(f"{name}: {prefix.strip()} receipt count mismatch")
        arms[name] = dict(setup=setup, receipt=receipt, stance=stance, rows=rows)

    stock, candidate = arms["stock"]["rows"], arms["candidate"]["rows"]
    shared = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
              "cost", "enemy_cost", "hp", "enemy_hp", "owner_factions", "subject_stance", "opponent_stance")
    grouped = defaultdict(list)
    flips = []
    for a, b in zip(stock, candidate):
        if tuple(a[k] for k in shared) != tuple(b[k] for k in shared):
            raise ValueError(f"Matched fixture changed at round {a['result']['round']}")
        if a["subject_stance"] != b["subject_stance"] or a["opponent_stance"] != b["opponent_stance"]:
            raise ValueError(f"Stance changed at round {a['result']['round']}")
        key = (a["actor_id"], a["opponent"], a["role"])
        ra, rb = a["result"], b["result"]
        sample = dict(gap=a["gap"], orientation=a["orientation"],
            owner_factions=a["owner_factions"], count=a["count"], enemy_count=a["enemy_count"],
            stock_outcome=ra["outcome"], candidate_outcome=rb["outcome"],
            stock_survived=ra["survived"], candidate_survived=rb["survived"],
            stock_enemy_survived=ra["enemy_survived"], candidate_enemy_survived=rb["enemy_survived"],
            stock_hp_pct=ra["hp_pct"], candidate_hp_pct=rb["hp_pct"],
            stock_enemy_hp_pct=ra["enemy_hp_pct"], candidate_enemy_hp_pct=rb["enemy_hp_pct"],
            stock_first_hurt=ra["first_hurt"], candidate_first_hurt=rb["first_hurt"],
            stock_first_loss=ra["first_loss"], candidate_first_loss=rb["first_loss"],
            stock_enemy_first_hurt=ra["enemy_first_hurt"], candidate_enemy_first_hurt=rb["enemy_first_hurt"],
            stock_enemy_first_loss=ra["enemy_first_loss"], candidate_enemy_first_loss=rb["enemy_first_loss"],
            stock_ticks=ra["ticks"], candidate_ticks=rb["ticks"])
        grouped[key].append(sample)
        if ra["outcome"] != rb["outcome"]:
            flips.append(dict(actor_id=key[0], opponent=key[1], role=key[2], **sample))

    map_a, map_b = arms["stock"]["setup"]["map_hashes"], arms["candidate"]["setup"]["map_hashes"]
    for key in ("map.bin", "map.yaml", "test.lua"):
        if map_a.get(key) != map_b.get(key):
            raise ValueError(f"Map setup differs between arms: {key}")
    pair_summaries = []
    for key, samples in sorted(grouped.items()):
        pair_summaries.append(dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(samples),
            stock_outcomes=dict(Counter(s["stock_outcome"] for s in samples)),
            candidate_outcomes=dict(Counter(s["candidate_outcome"] for s in samples)),
            changed_rounds=sum(s["stock_outcome"] != s["candidate_outcome"] for s in samples), rounds=samples))
    report = dict(status="validated matched native-order trial; diagnostic only", seed=880916,
        plan_sha256=PLAN_SHA, stock_rules="d9bca9e2fa09800d", candidate_rules="cdd205a38774b678",
        dll_hash=DLL, rounds_per_arm=144, pairs=36,
        stock_native_stance_units=arms["stock"]["stance"]["native_applied_unit_receipts"],
        candidate_native_stance_units=arms["candidate"]["stance"]["native_applied_unit_receipts"],
        end_state_samples_per_arm=288,
        stock_active_seconds=arms["stock"]["receipt"]["active_seconds"],
        candidate_active_seconds=arms["candidate"]["receipt"]["active_seconds"],
        outcome_counts=dict(stock=dict(Counter(r["result"]["outcome"] for r in stock)),
                            candidate=dict(Counter(r["result"]["outcome"] for r in candidate))),
        outcome_flip_count=len(flips), flips=flips, pair_summaries=pair_summaries,
        result_paths={"stock": str(STOCK), "candidate": str(CAND)})
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Rifle-escort-04 matched: 144 rounds, 36 pairs, {len(flips)} outcome flips")


if __name__ == "__main__":
    main()
