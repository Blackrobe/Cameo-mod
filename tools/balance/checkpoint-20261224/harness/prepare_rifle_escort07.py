"""Stage and freeze the 6-pair rifle-escort-07 trial without launching a game."""
import csv
import hashlib
import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import army_trial
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = HERE / "lean-baseline"
COVERAGE = ROOT / "combat-coverage" / "rifle-escort-07"
NATIVE = ROOT / "foreman" / "rifle-escort-07-native-crosscheck.json"
RUNTIME = HERE / "rifle-escort-07-dev"
SOURCE_PLAN = HERE / "rifle-escort-07-source-plan-v1"
PACKED_PLAN = HERE / "rifle-escort-07-mixed-plan-v1"
OUT = HERE / "rifle-escort-07-preflight-v1.json"
EXPECTED_RULES = "34552a097db3b057"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
SEED = 880919
ASSET_EXTENSIONS = set(".png .vxl .hva .aud .wav .shp .mix .pal .tem .des .sno .urb .lun .ubn .fnt .ogg .avi .vqa .wsa .flac .ttf".split())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def has_link(path):
    return path.is_symlink() or (path.is_junction() if hasattr(path, "is_junction") else False)


def stage_runtime(receipt, native):
    h.require(BASE.is_dir() and not RUNTIME.exists(), "Missing lean baseline or rifle-07 runtime already exists")
    h.require(native["before"].startswith("d9bca9e2fa09800d") and
              native["after"].startswith(EXPECTED_RULES) and
              native["patch"] == receipt["patch"], "Rifle-07 native crosscheck mismatch")
    files = receipt["files"]
    h.require(len(files) == 13, "Rifle-07 full overlay no longer has 13 resolved files")
    for rel, hashes in files.items():
        source = COVERAGE / "after" / rel
        h.require((BASE / rel).is_file() and sha(BASE / rel) == hashes["before"],
                  f"Rifle-07 stock input changed: {rel}")
        h.require(source.is_file() and sha(source) == hashes["after"],
                  f"Rifle-07 overlay input changed: {rel}")

    def no_links(directory, names):
        for name in names:
            path = Path(directory) / name
            h.require(not has_link(path), f"Linked source path in runtime clone: {path}")
        return []

    def copy_private(src, dst):
        source = Path(src)
        h.require(not has_link(source), f"Linked file in runtime clone: {source}")
        rel = source.relative_to(BASE).as_posix()
        in_art_tree = rel.startswith("mods/cameo/") and not rel.startswith("mods/cameo/maps/")
        if in_art_tree and source.suffix.lower() in ASSET_EXTENSIONS:
            try:
                os.link(source, dst)
                return dst
            except OSError:
                pass
        return shutil.copy2(source, dst)

    shutil.copytree(BASE, RUNTIME, copy_function=copy_private, ignore=no_links, symlinks=True)
    for rel, hashes in sorted(files.items()):
        target = RUNTIME / rel
        source = COVERAGE / "after" / rel
        h.require(target.is_file() and not has_link(target), f"Rifle-07 target is not private: {rel}")
        shutil.copy2(source, target)
        h.require(sha(target) == hashes["after"], f"Rifle-07 applied hash mismatch: {rel}")
    h.arena.DEV = RUNTIME
    h._fingerprint = h._stat = None
    rules, dll = army_trial.runtime_fingerprint(h)
    h.require(rules == EXPECTED_RULES and dll == DLL,
              f"Rifle-07 staged fingerprint mismatch: {rules} / {dll}")
    return dict(runtime=str(RUNTIME), rules_hash=rules, dll_hash=dll,
        changed_files=len(files), changed_paths=sorted(files),
        receipt_sha256=sha(COVERAGE / "receipt.json"),
        native_crosscheck_sha256=sha(NATIVE),
        hardlink_policy="Only immutable non-map Cameo art from the approved extension allowlist may share storage.")


def stage_plan():
    h.require(not SOURCE_PLAN.exists() and not PACKED_PLAN.exists(), "Rifle-07 plan output already exists")
    pairs_path, stances_path, ids_path, safety_path = (COVERAGE / name for name in
        ("pairs.csv", "stances.csv", "ids.txt", "safety.csv"))
    pair_rows, stance_rows = read_rows(pairs_path), read_rows(stances_path)
    safety_rows = read_rows(safety_path)
    ids = [x.strip().lower() for x in ids_path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    h.require(len(pair_rows) == len(stance_rows) == 6 and len(ids) == len(set(ids)),
              "Rifle-07 requires exactly six unique pair and stance rows")
    h.require(set(ids) == {row["actor_id"] for row in pair_rows}, "Rifle-07 IDs and subjects differ")
    h.require(all(row["applicable_triggers"] == row["products"] == row["possible_hazards"] == "[]"
                  for row in safety_rows if row["actor"] in set(ids)),
              "Rifle-07 has an unhandled product or persistent hazard")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances and row["subject_stance"] == row["opponent_stance"] == "AttackAnything" and
                  row["case"] == "both_ai", f"Rifle-07 native stance mismatch: {key}")
        stances[key] = row
    h.require({(r["actor_id"], r["opponent"], r["role"]) for r in pair_rows} == set(stances),
              "Rifle-07 pair and stance keys differ")

    locked.configure()
    h.plan(SimpleNamespace(actors=HERE / "actors-d3b167a46a47.csv", ids=None,
        ids_file=ids_path, pairs=pairs_path, exclude_runs=None,
        roles=["intended", "counter", "peer"], budget=3000, no_controls=True, out=SOURCE_PLAN))
    source, source_sha = h.read_plan(SOURCE_PLAN)
    h.require(not source["skipped"], f"Rifle-07 skipped pairs: {source['skipped']}")
    seen = set()
    rows_by_key = {(r["actor_id"], r["opponent"], r["role"]): r for r in pair_rows}
    for batch in source["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances and key in rows_by_key, f"Unmatched Rifle-07 case: {key}")
            pair, stance = rows_by_key[key], stances[key]
            h.require(record["case"] == "both_ai" and record["count"] == int(pair["subject_count"]) and
                      record["enemy_count"] == int(pair["opponent_count"]) and
                      record["cost"] * record["count"] == int(pair["subject_spend"]) and
                      record["enemy_cost"] * record["enemy_count"] == int(pair["opponent_spend"]),
                      f"Rifle-07 actor, count or spend changed: {key}")
            record["subject_stance"] = stance["subject_stance"]
            record["opponent_stance"] = stance["opponent_stance"]
            record["stance_case"] = stance["case"]
            seen.add(key)
    h.require(seen == set(stances), "Rifle-07 source plan lost curated pairs")
    source["sha256"] = h.digest(source)
    h.dump(SOURCE_PLAN / "plan.json", source)
    m.mixed_plan(SOURCE_PLAN, PACKED_PLAN)
    packed, packed_sha = h.read_plan(PACKED_PLAN)
    h.require(len(packed["batches"]) == 1 and len(packed["batches"][0]["records"]) == 24,
              "Rifle-07 must be one 24-round map")
    records = packed["batches"][0]["records"]
    h.require(all(r["subject_stance"] == r["opponent_stance"] == "AttackAnything" for r in records) and
              all([r["orientation"] for r in records[i:i+4]] == [1, -1, 1, -1] and
                  [r["gap"] for r in records[i:i+4]] == [4, 4, 12, 12]
                  for i in range(0, 24, 4)), "Rifle-07 exact mirrored starts changed")
    return dict(source_plan_sha256=source_sha, packed_plan_sha256=packed_sha,
        input_hashes={name: sha(COVERAGE / name) for name in ("pairs.csv", "stances.csv", "ids.txt", "safety.csv")},
        pairs=len(stances), rounds=len(records), cap_ticks=1250,
        per_pair_spend=[dict(actor_id=row["actor_id"], opponent=row["opponent"], role=row["role"],
            subject_spend=int(row["subject_spend"]), opponent_spend=int(row["opponent_spend"])) for row in pair_rows])


def main():
    h.require(not OUT.exists(), "Rifle-07 preflight already exists")
    receipt = h.load(COVERAGE / "receipt.json")
    native = h.load(NATIVE)
    h.require(sha(NATIVE).startswith("8b2dc8c93682") and
              native["after"].startswith(EXPECTED_RULES) and native["before"].startswith("d9bca9e2fa09800d"),
              "Rifle-07 native crosscheck is not the approved receipt")
    runtime = stage_runtime(receipt, native)
    plan = stage_plan()
    h.dump(OUT, dict(status="verified 04 vs 07 matched candidate; private 07 runtime",
        seed=SEED, plan=plan, runtime=runtime, baseline_runtime=str(HERE / "rifle-escort-04-candidate-dev"),
        baseline_rules_hash="cdd205a38774b678", native_crosscheck_prefix="8b2dc8c93682"))
    print(f"Rifle-escort-07 ready: 6 pairs, 24 rounds per arm, seed {SEED}; rules {runtime['rules_hash']}")


if __name__ == "__main__":
    main()
