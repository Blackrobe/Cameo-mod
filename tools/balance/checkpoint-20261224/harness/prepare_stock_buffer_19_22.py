"""Freeze tripod-price-01 and native Wave 3 19–22 stock plans."""
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COVERAGE = ROOT / "combat-coverage"
ACTORS = HERE / "actors-d3b167a46a47.csv"
TRIPOD = COVERAGE / "tripod-price-01"
BUFFER = COVERAGE / "driver-buffer-21-22.csv"
TRIPOD_PLAN = HERE / "tripod-price-01-mixed-plan-v2"
TRIPOD_SOURCE = HERE / "tripod-price-01-source-plan-v2"
QUEUE_OUT = HERE / "wave3-19-22-queue-preflight-v2.json"
TRIPOD_OUT = HERE / "tripod-price-01-preflight-v2.json"
SEEDS = {"wave3-19": 880522, "wave3-20": 880523, "wave3-21": 880524, "wave3-22": 880525}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def frozen_plan(name, source, expected_pairs, seed, expected_count=36):
    pairs_path, stances_path, ids_path = (source / x for x in ("pairs.csv", "stances.csv", "ids.txt"))
    h.require(sha(pairs_path) == expected_pairs, f"{name}: pair file differs from queue receipt")
    pairs, stance_rows = read_rows(pairs_path), read_rows(stances_path)
    h.require(len(pairs) == len(stance_rows) == expected_count, f"{name}: expected {expected_count} pair and stance rows")
    ids = [line.strip().lower() for line in ids_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    h.require(len(ids) == 6 and len(ids) == len(set(ids)), f"{name}: ID list changed")
    stance_map = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stance_map and row["subject_stance"] == row["opponent_stance"] == "AttackAnything",
                  f"{name}: unsupported or duplicate stance row {key}")
        stance_map[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pairs} == set(stance_map),
              f"{name}: pairs and stance keys differ")
    source_plan = HERE / f"{name}-source-plan-v2"
    packed_plan = HERE / f"{name}-mixed-plan-v2"
    h.plan(SimpleNamespace(actors=ACTORS, ids=None, ids_file=ids_path, pairs=pairs_path,
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=source_plan))
    plan, source_sha = h.read_plan(source_plan)
    h.require(not plan["skipped"], f"{name}: unplanned pairs {plan['skipped']}")
    records = [r for batch in plan["batches"] for r in batch["records"]]
    h.require(len(records) == expected_count * 4, f"{name}: wrong number of orientation/gap starts")
    seen = set()
    for record in records:
        key = (record["actor_id"], record["opponent"], record["role"])
        h.require(key in stance_map and record["case"] == "both_ai", f"{name}: unexpected plan row {key}")
        row = stance_map[key]
        record["subject_stance"] = row["subject_stance"]
        record["opponent_stance"] = row["opponent_stance"]
        record["stance_case"] = row["case"]
        seen.add(key)
    h.require(seen == set(stance_map), f"{name}: missing a curated pair")
    plan["sha256"] = h.digest(plan)
    h.dump(source_plan / "plan.json", plan)
    m.mixed_plan(source_plan, packed_plan)
    packed, packed_sha = h.read_plan(packed_plan)
    packed_records = [r for b in packed["batches"] for r in b["records"]]
    h.require(len(packed["batches"]) == 1 and len(packed_records) == expected_count * 4 and
              all(r["subject_stance"] == r["opponent_stance"] == "AttackAnything" for r in packed_records),
              f"{name}: unexpected packed native plan")
    return dict(name=name, plan=str(packed_plan), seed=seed, pairs=expected_count,
        rounds=len(packed_records), source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        input_hashes={x: sha(source / x) for x in ("pairs.csv", "stances.csv", "ids.txt")},
        subjects=sorted({r["actor_id"] for r in packed_records}))


def main():
    h.require(not QUEUE_OUT.exists() and not TRIPOD_OUT.exists(), "Stock buffer preflight already exists")
    locked.configure()
    entries = []
    buffer_rows = {int(r["batch"]): r for r in read_rows(BUFFER)}
    h.require(set(buffer_rows) == {21, 22}, "Driver buffer has an unexpected row set")
    for name in ("wave3-19", "wave3-20"):
        source = COVERAGE / name
        release = h.load(source / "release.json")
        for rel, expected in release["files"].items():
            h.require(sha(source / rel) == expected, f"{name}: frozen release file changed: {rel}")
        h.require(release["baseline"] == "d9bca9e2fa09800d" and release["prior_pairs"] == 0,
                  f"{name}: wrong baseline or overlap marker")
        entries.append(frozen_plan(name, source, release["files"]["pairs.csv"], SEEDS[name]))
    for number in (21, 22):
        name = f"wave3-{number}"
        row = buffer_rows[number]
        source = COVERAGE / name
        h.require(Path(row["pair_file"]).resolve() == (source / "pairs.csv").resolve() and
                  sha(source / "pairs.csv") == row["pair_hash"], f"{name}: driver buffer pair receipt mismatch")
        checks_path = source / "required-inputs.json"
        h.require(checks_path.is_file() and sha(checks_path) == row["checks"],
                  f"{name}: curated validation source differs from driver buffer")
        entries.append(frozen_plan(name, source, row["pair_hash"], SEEDS[name]))

    h.require(not TRIPOD_PLAN.exists() and not TRIPOD_SOURCE.exists(), "Tripod plan already exists")
    scope = h.load(TRIPOD / "scope.json")
    for name, expected in scope["files"].items():
        h.require(sha(TRIPOD / name) == expected, f"Tripod-price input changed: {name}")
    pairs_path, stances_path, safety_path, ids_path = (TRIPOD / x for x in
        ("pairs.csv", "stances.csv", "safety.csv", "ids.txt"))
    pairs, stance_rows, safety_rows = read_rows(pairs_path), read_rows(stances_path), read_rows(safety_path)
    ids = [line.strip().lower() for line in ids_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    h.require(len(pairs) == len(stance_rows) == 8 and set(ids) == {"scrin_annihilator_tripod", "scrin_reaper_tripod"},
              "Tripod-price pair/actor count changed")
    h.require(all(row["subject_stance"] == row["opponent_stance"] == "AttackAnything" and row["baseline"] == "stock"
                  for row in stance_rows), "Tripod-price must stay native and stock-only")
    h.require(all(row["products"] == row["possible_hazards"] == row["applicable_triggers"] == "[]"
                  for row in safety_rows), "Tripod-price safety effects changed")
    h.plan(SimpleNamespace(actors=ACTORS, ids=None, ids_file=ids_path, pairs=pairs_path,
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=TRIPOD_SOURCE))
    source_plan, source_sha = h.read_plan(TRIPOD_SOURCE)
    h.require(not source_plan["skipped"], f"Tripod-price skipped rows: {source_plan['skipped']}")
    records = [r for b in source_plan["batches"] for r in b["records"]]
    h.require(len(records) == 32, f"Tripod-price must yield 32 starts, got {len(records)}")
    grouped = {}
    for r in records:
        key = (r["actor_id"], r["opponent"], r["role"])
        grouped.setdefault(key, []).append(r)
    h.require(len(grouped) == 8 and all(len(rows) == 4 for rows in grouped.values()), "Tripod-price pair coverage changed")
    expected_counts = {"scrin_annihilator_tripod": 6, "scrin_reaper_tripod": 5}
    for (actor, opponent, role), rows in grouped.items():
        first = rows[0]
        h.require(first["count"] == expected_counts[actor] and first["cost"] * first["count"] == 15000,
                  f"Tripod-price subject spend/count mismatch: {actor}")
        expected_enemy = 12 if opponent in ("td_gdi_predatortank", "ra1_allies_tankdestroyer") else 10
        h.require(first["enemy_count"] == expected_enemy, f"Tripod-price opponent count mismatch: {opponent}")
        expected_spend = 14400 if opponent == "ra1_allies_tankdestroyer" else 15000
        h.require(first["enemy_cost"] * first["enemy_count"] == expected_spend,
                  f"Tripod-price opponent spend mismatch: {opponent}")
        if role != "counter":
            h.require(role in ("intended", "peer"), f"Unexpected tripod-price role {role}")
    stance_map = {(r["actor_id"], r["opponent"], r["role"]): r for r in stance_rows}
    h.require(set(stance_map) == set(grouped), "Tripod-price stance rows differ from pair rows")
    for batch in source_plan["batches"]:
        for r in batch["records"]:
            stance = stance_map[(r["actor_id"], r["opponent"], r["role"])]
            r["subject_stance"] = stance["subject_stance"]
            r["opponent_stance"] = stance["opponent_stance"]
            r["stance_case"] = stance["case"]
    source_plan["sha256"] = h.digest(source_plan)
    h.dump(TRIPOD_SOURCE / "plan.json", source_plan)
    m.mixed_plan(TRIPOD_SOURCE, TRIPOD_PLAN)
    packed, packed_sha = h.read_plan(TRIPOD_PLAN)
    h.require(len(packed["batches"]) == 1 and len(packed["batches"][0]["records"]) == 32,
              "Tripod-price packed plan changed")
    tripod_report = dict(status="verified explicit near-equal tripod-price stock plan", seed=880619,
        baseline="d9bca9e2fa09800d", cap_ticks=1250, pairs=8, rounds=32,
        source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        input_hashes={x: sha(TRIPOD / x) for x in ("pairs.csv", "stances.csv", "safety.csv", "ids.txt")},
        explicit_counts={"annihilator": 6, "reaper": 5, "predator_or_tank_destroyer": 12,
                         "spider_or_zone_trooper": 10},
        source_scope=scope["open"])
    h.dump(TRIPOD_OUT, tripod_report)
    h.dump(QUEUE_OUT, dict(status="prepacked stock queue; not launched", runtime="d9bca9e2fa09800d",
        tripods=tripod_report, wave3=entries, launch_order=["tripod-price-01", "wave3-19", "wave3-20",
        "wave3-21", "wave3-22"], total_wave3_rounds=sum(row["rounds"] for row in entries)))
    print("Stock buffer ready: tripod-price-01 32 rounds; wave3-19..22 576 rounds, seeds 880522..525")


if __name__ == "__main__":
    main()
