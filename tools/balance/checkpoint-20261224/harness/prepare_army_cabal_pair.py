"""Build matched owner-locked Army-03 + CABAL-02 ground pair plans."""
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage"
ARMY = COVERAGE / "army-03"
CABAL = COVERAGE / "cabal-02"
SOURCE_PAIRS = HERE / "army-cabal-01-pairs.csv"
IDS_FILE = HERE / "army-cabal-01-ids.txt"
BASE_SOURCE = HERE / "army-cabal-01-baseline-source-plan-v2"
CAND_SOURCE = HERE / "army-cabal-01-candidate-source-plan-v2"
BASE_PACKED = HERE / "army-cabal-01-baseline-plan-v2"
CAND_PACKED = HERE / "army-cabal-01-candidate-plan-v2"
SEED = 880513


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_pairs():
    rows = []
    with (ARMY / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rows.append(dict(actor_id=row["actor_id"], opponent=row["opponent"], role=row["role"],
                category="army-ground", case="army03", prediction=row["why"],
                subject_count=row["na"], opponent_count=row["nb"]))
    with (CABAL / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            # Exclude both Apache cases; death can leave persistent Tiberium terrain.
            if row["opponent"] == "td_nod_apacheattackhelicopter":
                continue
            rows.append(dict(actor_id=row["actor_id"], opponent=row["opponent"], role=row["role"],
                category=row["category"], case=row["case"], prediction=row["prediction"],
                subject_count=row["subject_count"], opponent_count=row["opponent_count"]))
    h.require(len(rows) == 18, f"Expected 8 Army and 10 non-Apache CABAL pairs, found {len(rows)}")
    fields = ["actor_id", "opponent", "role", "category", "case", "prediction",
              "subject_count", "opponent_count"]
    if SOURCE_PAIRS.exists():
        with SOURCE_PAIRS.open(encoding="utf-8-sig", newline="") as f:
            saved = list(csv.DictReader(f))
        h.require(saved == rows, "Frozen Army/CABAL pair input changed")
    else:
        with SOURCE_PAIRS.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    if IDS_FILE.exists():
        h.require(IDS_FILE.read_text(encoding="utf-8-sig") ==
                  "army_machinegunner\ncabal_dissolver\ncabal_rocketcyborg\n", "Frozen actor IDs changed")
    else:
        with IDS_FILE.open("x", encoding="utf-8", newline="") as f:
            f.write("army_machinegunner\ncabal_dissolver\ncabal_rocketcyborg\n")
    return rows


def build_arm(rows, name, ledger, source, packed, missing_dissolver):
    h.plan(SimpleNamespace(actors=ledger, ids=None, ids_file=IDS_FILE, pairs=SOURCE_PAIRS,
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=source))
    plan, _ = h.read_plan(source)
    h.require(not plan["skipped"], f"{name}: unexpected skipped rows {plan['skipped']}")
    pair_set = {(r["actor_id"], r["opponent"], r["role"]) for row in rows
                for r in [row]}
    seen = set()
    round_counts = {}
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in pair_set, f"{name}: unexpected pair {key}")
            seen.add(key)
            round_counts[key] = round_counts.get(key, 0) + 1
            record["subject_stance"] = ("unavailable" if missing_dissolver and
                record["actor_id"] == "cabal_dissolver" else "AttackAnything")
            record["opponent_stance"] = "AttackAnything"
            record["stance_case"] = "native-both-ai"
    h.require(seen == pair_set and len(pair_set) == 18, f"{name}: curated pair set mismatch")
    h.require(all(round_counts[key] == 4 for key in pair_set), f"{name}: missing mirrored starts")
    plan["source_pairs_sha256"] = sha(SOURCE_PAIRS)
    plan["seed"] = SEED
    plan["trial"] = "Army-03 + CABAL-02 paired stock/candidate diagnostic; Apache excluded for terrain hazard"
    plan["sha256"] = h.digest(plan)
    h.dump(source / "plan.json", plan)
    m.mixed_plan(source, packed)
    packed_plan, packed_sha = h.read_plan(packed)
    h.require(len(packed_plan["batches"]) == 1 and len(packed_plan["batches"][0]["records"]) == 72,
              f"{name}: expected one 72-round game")
    return packed_sha


def main():
    outputs = (BASE_SOURCE, CAND_SOURCE, BASE_PACKED, CAND_PACKED)
    h.require(not any(path.exists() for path in outputs), "Army/CABAL plan output already exists")
    army_prov = __import__("json").loads((ARMY / "provenance.json").read_text(encoding="utf-8-sig"))
    cabal_receipt = __import__("json").loads((CABAL / "receipt.json").read_text(encoding="utf-8-sig"))
    h.require(army_prov["pairs"] == "3833351c0ef4aead6a6158d0914c03b5bbeaf32d71e453a2efcb11acf934b8af",
              "Unexpected Army-03 pairs")
    h.require(cabal_receipt["patch"] == "b634841967b4df86256aa427653b1a8e9488f2b2db8059dda12f516182b92dba",
              "Unexpected CABAL-02 patch")
    rows = write_pairs()
    locked.configure()

    baseline_actors = HERE / "actors-d3b167a46a47.csv"
    candidate_actors = HERE / "army-cabal-01-candidate-actors.csv"
    actors = h.read_actors(baseline_actors)
    h.require(actors["army_machinegunner"]["hp"] == "19000", "Unexpected stock MG HP")
    actors["army_machinegunner"]["hp"] = "36000"
    if candidate_actors.exists():
        saved_actors = h.read_actors(candidate_actors)
        h.require(saved_actors == actors, "Frozen candidate actor ledger differs from intended MG HP only")
    else:
        with candidate_actors.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(next(iter(actors.values()))))
            writer.writeheader()
            writer.writerows(actors.values())

    base_sha = build_arm(rows, "baseline", baseline_actors, BASE_SOURCE, BASE_PACKED, True)
    cand_sha = build_arm(rows, "candidate", candidate_actors, CAND_SOURCE, CAND_PACKED, False)
    baseline, _ = h.read_plan(BASE_PACKED)
    candidate, _ = h.read_plan(CAND_PACKED)
    a = baseline["batches"][0]["records"]
    b = candidate["batches"][0]["records"]
    h.require(len(a) == len(b) == 72, "Paired plan round count changed")
    keys = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
            "owner_factions", "cost", "enemy_cost", "enemy_hp")
    h.require([[r[k] for k in keys] for r in a] == [[r[k] for k in keys] for r in b],
              "Baseline/candidate fixture, owner, order or opponent HP mismatch")
    for old, new in zip(a, b):
        expected = 36000 if old["actor_id"] == "army_machinegunner" else old["hp"]
        h.require(new["hp"] == expected, "Unexpected candidate subject HP difference")
        if old["actor_id"] == "cabal_dissolver":
            h.require(old["subject_stance"] == "unavailable" and new["subject_stance"] == "AttackAnything",
                      "Dissolver native stance evidence differs from resolved rules")
        else:
            h.require(old["subject_stance"] == new["subject_stance"] == "AttackAnything",
                      "Unexpected stance change")
        h.require(old["opponent_stance"] == new["opponent_stance"] == "AttackAnything",
                  "Unexpected opponent stance")
    report = dict(status="verified paired trial plans", seed=SEED, pair_count=18, rounds=72,
        army_pairs=8, cabal_pairs=10, apache_pairs_excluded=2,
        source_pairs_sha256=sha(SOURCE_PAIRS), baseline_plan_sha256=sha(BASE_PACKED / "plan.json"),
        candidate_plan_sha256=sha(CAND_PACKED / "plan.json"), baseline_packed_digest=base_sha,
        candidate_packed_digest=cand_sha, baseline_mg_hp=19000, candidate_mg_hp=36000,
        dissolver_stance={"baseline": "getter nil; no setter", "candidate": "AttackAnything"},
        exact_same_owner_fixture_order=True)
    h.dump(HERE / "army-cabal-01-plan-preflight-v2.json", report)
    print(f"Army/CABAL: 18 exact pairs / 72 rounds / paired owner/order proof; seed {SEED}")


if __name__ == "__main__":
    main()
