"""Aggregate native-order Wave 3 receipts without merging unmatched samples."""
import csv
from collections import defaultdict
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
RUNS = (("wave3-01", "wave3-01-seed-880501"),
        ("wave3-02", "wave3-02-seed-880502"),
        ("wave3-03", "wave3-03-seed-880503"))
CSV_OUT = HERE / "wave3-native-results.csv"
JSON_OUT = HERE / "wave3-native-summary.json"


def main():
    rows, packs, actors = [], [], defaultdict(lambda: dict(rounds=0, wins=0, losses=0, timeouts=0,
                                                               own_hp=0, enemy_hp=0, ticks=0))
    for name, run_name in RUNS:
        run = HERE / run_name
        setup, receipts = h.load(run / "setup.json"), h.load(run / "actor_receipts.json")
        stance = h.load(run / "stance-validation.json")
        h.require(setup["seed"] in (880501, 880502, 880503), f"Unexpected seed for {name}")
        h.require(stance["status"] == "verified" and stance["native_applied_unit_receipts"] > 0,
                  f"Missing native stance proof for {name}")
        h.require(len(receipts) == 144, f"Unexpected round count for {name}")
        tally = dict(rounds=len(receipts), wins=0, losses=0, timeouts=0,
                     actors=sorted({r["actor_id"] for r in receipts}),
                     plan_sha256=setup["plan_sha256"], seed=setup["seed"],
                     rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"],
                     native_stance_units=stance["native_applied_unit_receipts"])
        for index, receipt in enumerate(receipts, 1):
            result = receipt["result"]
            outcome = result["outcome"]
            tally["wins"] += outcome == "won"
            tally["losses"] += outcome == "lost"
            tally["timeouts"] += outcome == "timeout"
            actor = actors[receipt["actor_id"]]
            actor["rounds"] += 1
            actor["wins"] += outcome == "won"
            actor["losses"] += outcome == "lost"
            actor["timeouts"] += outcome == "timeout"
            actor["own_hp"] += result["hp_pct"]
            actor["enemy_hp"] += result["enemy_hp_pct"]
            actor["ticks"] += result["ticks"]
            rows.append(dict(pack=name, round=index, actor_id=receipt["actor_id"],
                opponent=receipt["opponent"], role=receipt["role"], gap=receipt["gap"],
                orientation=receipt["orientation"], owner_factions="|".join(receipt["owner_factions"]),
                count=receipt["count"], enemy_count=receipt["enemy_count"],
                spend_gap_pct=receipt["spend_gap_pct"], outcome=outcome,
                own_survivors=result["survived"], enemy_survivors=result["enemy_survived"],
                own_hp=result["hp"], enemy_hp=result["enemy_hp"],
                own_hp_pct=result["hp_pct"], enemy_hp_pct=result["enemy_hp_pct"],
                ticks=result["ticks"], own_first_loss=result["first_loss"],
                enemy_first_loss=result["enemy_first_loss"], seed=setup["seed"]))
        packs.append(tally)
    fields = list(rows[0])
    with CSV_OUT.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)
    summary = dict(status="verified native AttackAnything on both sides", total_rounds=len(rows),
                   packs=packs,
                   actors={actor: dict(v, mean_own_hp_pct=round(v["own_hp"] / v["rounds"], 3),
                                       mean_enemy_hp_pct=round(v["enemy_hp"] / v["rounds"], 3),
                                       mean_ticks=round(v["ticks"] / v["rounds"], 2))
                           for actor, v in sorted(actors.items())},
                   results_csv=str(CSV_OUT))
    h.dump(JSON_OUT, summary)
    print(f"Wave 3 aggregate: {len(rows)} results, {len(actors)} subject actors; {JSON_OUT}")


if __name__ == "__main__":
    main()
