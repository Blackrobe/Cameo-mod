"""Stage the matched Army-03 36k baseline and Army-04 54k private probe."""
import csv
import hashlib
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import army_trial
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
COVERAGE = HERE.parent / "combat-coverage"
ARMY03 = COVERAGE / "army-03"
ARMY04 = COVERAGE / "army-04"
SOURCE_PAIRS = ARMY04 / "pairs.csv"
IDS = ARMY04 / "ids.txt"
STANCES = ARMY04 / "stances.csv"
ISOLATION = json.loads((HERE.parent / "foreman" / "army04-isolation.json").read_text(encoding="utf-8-sig"))
RUNTIMES = {
    "baseline": (ARMY03, HERE / "army-04-army03-dev", ISOLATION["before"][:16], 36000),
    "candidate": (ARMY04, HERE / "army-04-army04-dev", ISOLATION["after"][:16], 54000),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def stage_runtime(name, coverage, target, expected_rules):
    receipt = json.loads((coverage / "receipt.json").read_text(encoding="utf-8-sig"))
    for rel, hashes in receipt["files"].items():
        h.require(sha(coverage / "before" / rel) == hashes["before"], f"{name}: before-file provenance changed: {rel}")
        h.require(sha(coverage / "after" / rel) == hashes["after"], f"{name}: after-file changed: {rel}")
        h.require(sha(coverage / "after" / rel) == ISOLATION["delta03" if name == "baseline" else "delta04"][rel]["after"],
                  f"{name}: after-file differs from the approved isolation receipt: {rel}")
    base_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    base_dll = tree_hashes(BASE, "OpenRA*.dll")
    if not target.exists():
        shutil.copytree(BASE, target)
        h.require(not any(p.is_symlink() for p in target.rglob("*")), f"{name}: candidate clone contains linked files")
        for rel in receipt["files"]:
            dest = target / rel
            h.require(dest.is_file() and not dest.is_symlink(), f"{name}: override target is not private: {rel}")
            shutil.copy2(coverage / "after" / rel, dest)
    else:
        h.require(target.is_dir(), f"{name}: existing output is not a directory")
    result_yaml = tree_hashes(target / "mods" / "cameo", "*.yaml")
    h.require(set(base_yaml) == set(result_yaml), f"{name}: YAML inventory changed")
    actual = {p for p in base_yaml if base_yaml[p] != result_yaml[p]}
    expected = {Path(p).relative_to("mods/cameo").as_posix() for p in receipt["files"]}
    h.require(actual == expected, f"{name}: unexpected YAML diff {sorted(actual ^ expected)}")
    h.require(tree_hashes(target, "OpenRA*.dll") == base_dll, f"{name}: DLL changed")
    h.arena.DEV = target
    h._fingerprint = h._stat = None
    rules, dll = army_trial.runtime_fingerprint(h)
    h.require(rules == expected_rules, f"{name}: effective rules hash mismatch {rules}")
    return dict(runtime=str(target), rules_hash=rules, dll_hash=dll,
        patch_sha256=receipt["patch"], overlay_files={rel: receipt["files"][rel] for rel in sorted(receipt["files"])},
        changed_yaml=sorted("mods/cameo/" + p for p in actual), unchanged_dll_count=len(base_dll))


def write_ledger(name, hp):
    ledger = h.read_actors(HERE / "actors-d3b167a46a47.csv")
    actor = ledger["army_machinegunner"]
    h.require(actor["cost"] == "560" and actor["armor"] == "Plate", f"{name}: unexpected Army MG price/armor")
    actor["hp"] = str(hp)
    path = HERE / f"army-04-{name}-actors.csv"
    if path.exists():
        h.require(h.read_actors(path) == ledger, f"Army-04 ledger differs from approved snapshot: {path}")
    else:
        with path.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(next(iter(ledger.values()))))
            writer.writeheader()
            writer.writerows(ledger.values())
    return path


def build_plan(name, ledger_path, hp):
    source = HERE / f"army-04-{name}-source-plan-v2"
    packed = HERE / f"army-04-{name}-mixed-plan-v2"
    h.require(not source.exists() and not packed.exists(), f"Army-04 v2 plan output exists: {name}")
    h.plan(SimpleNamespace(actors=ledger_path, ids=None, ids_file=IDS, pairs=SOURCE_PAIRS,
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=source))
    plan, _ = h.read_plan(source)
    h.require(not plan["skipped"], f"{name}: curated Army-04 pairs skipped: {plan['skipped']}")
    with STANCES.open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    stance = {(r["actor_id"], r["opponent"], r["role"]): r for r in stance_rows}
    h.require(len(stance) == 14 and all(r["subject_stance"] == r["opponent_stance"] == "AttackAnything"
                                       for r in stance_rows), "Army-04 stance scope changed")
    pair_counts = {(r["actor_id"], r["opponent"], r["role"]):
                   (int(r["subject_count"]), int(r["opponent_count"]))
                   for r in csv.DictReader(SOURCE_PAIRS.open(encoding="utf-8-sig", newline=""))}
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stance, f"{name}: unapproved Army-04 record: {key}")
            h.require(record["actor_id"] == "army_machinegunner" and record["hp"] == hp,
                      f"{name}: MG HP mismatch in plan: {record}")
            h.require((record["count"], record["enemy_count"]) == pair_counts[key] and
                      record["gap"] in (4, 12) and record["orientation"] in (-1, 1),
                      f"{name}: invalid pair control: {record}")
            row = stance[key]
            record["subject_stance"] = row["subject_stance"]
            record["opponent_stance"] = row["opponent_stance"]
            record["stance_case"] = row["case"]
            seen.add(key)
    h.require(seen == set(stance), f"{name}: Army-04 pair coverage mismatch")
    plan["seed"] = 880516
    plan["source_pairs_sha256"] = sha(SOURCE_PAIRS)
    plan["sha256"] = h.digest(plan)
    h.dump(source / "plan.json", plan)
    m.mixed_plan(source, packed)
    packed_plan, packed_sha = h.read_plan(packed)
    h.require(len(packed_plan["batches"]) == 1 and len(packed_plan["batches"][0]["records"]) == 56,
              f"{name}: expected one 56-round map")
    return dict(source=str(source), packed=str(packed), packed_sha256=packed_sha,
                source_sha256=sha(source / "plan.json"), records=packed_plan["batches"][0]["records"])


def main():
    locked.configure()
    h.require(sha(SOURCE_PAIRS) == ISOLATION["pairs"], "Army-04 pair hash changed")
    h.require(sha(STANCES) == ISOLATION["orders"], "Army-04 stance hash changed")
    r03 = json.loads((ARMY03 / "receipt.json").read_text(encoding="utf-8-sig"))
    r04 = json.loads((ARMY04 / "receipt.json").read_text(encoding="utf-8-sig"))
    h.require(r03["patch"] == sha(ARMY03 / "change.patch"), "Army-03 receipt/patch mismatch")
    h.require(r04["patch"] == sha(ARMY04 / "change.patch") and
              sha(ARMY04 / "receipt.json") == "7733582182208e2b808b26a853ba6715c69779788dbf9807ce2e6fe5f55e5ae9",
              "Army-04 receipt provenance changed")
    runtimes = {}
    plans = {}
    for name, (coverage, target, expected, hp) in RUNTIMES.items():
        runtimes[name] = stage_runtime(name, coverage, target, expected)
        ledger = write_ledger(name, hp)
        plans[name] = build_plan(name, ledger, hp)
    a = plans["baseline"]["records"]
    b = plans["candidate"]["records"]
    h.require(len(a) == len(b) == 56, "Army-04 pair count mismatch")
    keys = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
            "cost", "enemy_cost", "enemy_hp", "owner_factions", "subject_stance", "opponent_stance")
    h.require([tuple(r[k] for k in keys) for r in a] == [tuple(r[k] for k in keys) for r in b],
              "Army-04 baseline/candidate fixture mismatch beyond MG HP")
    h.require(all(r["hp"] == 36000 for r in a) and all(r["hp"] == 54000 for r in b),
              "Army-04 expected HP bracket mismatch")
    h.dump(HERE / "army-04-preflight.json", dict(status="verified paired 03/04 field probe",
        seed=880516, cap_ticks=1250, pairs=14, rounds_per_arm=56, gap=[4, 12], orientations=[1, -1],
        baseline_hp=36000, candidate_hp=54000, changed_actor="army_machinegunner", exact_same_fixtures=True,
        baseline_plan_sha256=plans["baseline"]["packed_sha256"],
        candidate_plan_sha256=plans["candidate"]["packed_sha256"], runtimes=runtimes))
    print("Army-04 paired preflight passed: 14 pairs x 4, 56 rounds per arm, seed 880516")


if __name__ == "__main__":
    main()
