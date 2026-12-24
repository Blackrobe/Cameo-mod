"""Freeze the approved stock Wave-3 23/24 batch with Atreides-owned light_inf."""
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
BUFFER = COVERAGE / "driver-buffer-23-24.csv"
OUT = HERE / "wave3-23-24-queue-preflight-v3.json"
SEEDS = {"wave3-23": 880526, "wave3-24": 880527}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def freeze(name, row):
    source = COVERAGE / name
    release = h.load(source / "release.json")
    h.require(release["baseline"] == "d9bca9e2fa09800d" and release["prior_pairs"] == 0,
              f"{name}: stock baseline or overlap receipt changed")
    for rel, expected in release["files"].items():
        h.require(sha(source / rel) == expected, f"{name}: release input changed: {rel}")
    h.require(Path(row["pair_file"]).resolve() == (source / "pairs.csv").resolve() and
              sha(source / "pairs.csv") == row["pair_hash"], f"{name}: driver-buffer pair receipt mismatch")
    checks = source / "required-inputs.json"
    h.require(checks.is_file() and sha(checks) == row["checks"], f"{name}: required-input check hash mismatch")
    pairs, stance_rows = read_rows(source / "pairs.csv"), read_rows(source / "stances.csv")
    h.require(len(pairs) == len(stance_rows) == 36, f"{name}: expected 36 pairs and stance rows")
    stance_map = {}
    for entry in stance_rows:
        key = (entry["actor_id"], entry["opponent"], entry["role"])
        h.require(key not in stance_map and entry["subject_stance"] == entry["opponent_stance"] == "AttackAnything" and
                  entry["case"] == "both_ai", f"{name}: invalid stance or duplicate key {key}")
        stance_map[key] = entry
    h.require({(p["actor_id"], p["opponent"], p["role"]) for p in pairs} == set(stance_map),
              f"{name}: pairs and stance row keys differ")
    source_plan = HERE / f"{name}-source-plan-v3"
    packed_plan = HERE / f"{name}-mixed-plan-v3"
    h.plan(SimpleNamespace(actors=ACTORS, ids=None, ids_file=source / "ids.txt", pairs=source / "pairs.csv",
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=source_plan))
    plan, source_sha = h.read_plan(source_plan)
    h.require(not plan["skipped"], f"{name}: skipped curated rows: {plan['skipped']}")
    records = [r for b in plan["batches"] for r in b["records"]]
    h.require(len(records) == 144, f"{name}: wrong record count")
    if name == "wave3-24":
        light_batches = [b for b in plan["batches"]
                         if any(r["actor_id"] == "light_inf" or r["opponent"] == "light_inf"
                                for r in b["records"])]
        h.require(light_batches, "wave3-24 has no light_inf owner batches")
        for batch in light_batches:
            for record in batch["records"]:
                if record["actor_id"] == "light_inf":
                    h.require(batch["factions"][0] == "atreides",
                              "light_inf subject must be Atreides-owned")
                if record["opponent"] == "light_inf":
                    h.require(batch["factions"][1] == "atreides",
                              "light_inf opponent must be Atreides-owned")
            h.require("ixian" not in batch["factions"] and "ordos" not in batch["factions"],
                      "light_inf routed through an excluded Ixian/Ordos owner")
    seen = set()
    for r in records:
        key = (r["actor_id"], r["opponent"], r["role"])
        h.require(key in stance_map, f"{name}: unpaired generated case {key}")
        stance = stance_map[key]
        r["subject_stance"] = stance["subject_stance"]
        r["opponent_stance"] = stance["opponent_stance"]
        r["stance_case"] = stance["case"]
        seen.add(key)
    h.require(seen == set(stance_map), f"{name}: missing curated pair")
    plan["sha256"] = h.digest(plan)
    h.dump(source_plan / "plan.json", plan)
    m.mixed_plan(source_plan, packed_plan)
    packed, packed_sha = h.read_plan(packed_plan)
    packed_records = [r for b in packed["batches"] for r in b["records"]]
    h.require(len(packed["batches"]) == 1 and len(packed_records) == 144 and
              all(r["subject_stance"] == r["opponent_stance"] == "AttackAnything" for r in packed_records),
              f"{name}: invalid owner-locked packed plan")
    if name == "wave3-24":
        light_cases = [r for r in packed_records if r["actor_id"] == "light_inf" or r["opponent"] == "light_inf"]
        h.require(light_cases and all((r["owner_factions"][0] == "atreides" if r["actor_id"] == "light_inf"
                                       else r["owner_factions"][1] == "atreides") for r in light_cases),
                  "packed light_inf owner changed from Atreides")
        h.require(all("ixian" not in r["owner_factions"] and "ordos" not in r["owner_factions"]
                      for r in packed_records if r["actor_id"] == "light_inf" or r["opponent"] == "light_inf"),
                  "light_inf routed through an excluded Ixian/Ordos owner")
    return dict(name=name, plan=str(packed_plan), seed=SEEDS[name], rounds=len(packed_records),
        pairs=36, subjects=sorted({r["actor_id"] for r in packed_records}),
        source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        input_hashes={x: sha(source / x) for x in ("pairs.csv", "stances.csv", "ids.txt", "safety.csv")},
        required_inputs_sha256=sha(checks), pair_file_sha256=sha(source / "pairs.csv"),
        light_inf_owner="atreides" if name == "wave3-24" else None)


def main():
    h.require(not OUT.exists(), "Wave3-23/24 queue preflight already exists")
    buffer = {int(row["batch"]): row for row in read_rows(BUFFER)}
    h.require(set(buffer) == {23, 24}, "Driver buffer 23/24 row set changed")
    locked.configure()
    reports = [freeze(f"wave3-{n}", buffer[n]) for n in (23, 24)]
    h.dump(OUT, dict(status="prepacked serial stock queue; not launched", baseline="d9bca9e2fa09800d",
        scope="Native both-AI stock field cases; 288 rounds. light_inf is explicitly Atreides-owned.",
        batches=reports))
    print("Wave3-23/24 ready: 288 rounds, seeds 880526/527; all light_inf cases Atreides-owned")


if __name__ == "__main__":
    main()
