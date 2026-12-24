"""Freeze the three independently staged rifle compact diagnostic arms."""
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
ROOT = HERE.parent
COVERAGE = ROOT / "combat-coverage" / "rifle-compact-04-06"
ACTORS = HERE / "actors-d3b167a46a47.csv"
SOURCE_PLAN = HERE / "rifle-compact-source-plan-v2"
PLAN_DIR = HERE / "rifle-compact-mixed-plan-v2"
OUT = HERE / "rifle-compact-preflight.json"
BASE = HERE / "lean-baseline"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
SEED = 880918
ARMS = (
    ("04", HERE / "rifle-escort-04-candidate-dev", "cdd205a38774b678",
     ROOT / "foreman" / "rifle-escort-04-native-crosscheck.json", "b3857f5c9bf385d459a357725f9fbe5186459179037b4fe784f5164ca04a2d0d"),
    ("05", HERE / "rifle-compact-05-dev", "6506f40297405a51",
     ROOT / "foreman" / "rifle-escort-05-native-crosscheck.json", "11699b081c1e"),
    ("06", HERE / "rifle-compact-06-dev", "be405abc9751dc78",
     ROOT / "foreman" / "rifle-escort-06-native-crosscheck.json", "df134eda1029"),
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def stage_arm(name, output, expected_rules, crosscheck, crosscheck_prefix):
    if name == "04":
        runtime = json.loads((HERE / "rifle-escort-04-candidate-runtime.json").read_text(encoding="utf-8-sig"))
        h.require(runtime["candidate_runtime"] == str(output) and runtime["rules_hash"] == expected_rules and
                  runtime["unchanged_dll_count"] == 15, "Existing rifle-04 trial runtime differs")
        h.require(sha(crosscheck).startswith(crosscheck_prefix), "Rifle-04 native approval changed")
        return dict(name=name, runtime=str(output), rules_hash=expected_rules, dll_hash=runtime["dll_hash"],
                    changed_yaml_count=runtime["changed_yaml_count"], crosscheck_sha256=sha(crosscheck),
                    provenance="existing exact rifle-escort-04 candidate runtime")

    coverage = ROOT / "combat-coverage" / f"rifle-escort-{name}"
    receipt_path = coverage / "receipt.json"
    receipt = h.load(receipt_path)
    h.require(receipt["patch"] == ("79146c5587c83d877f3ce967fd90bce0b732368e6860484c7439122a8b8bda9d"
                        if name == "05" else "661c861439850e5d386500ad4e949dd2caec7a508ee9932785f71f74d9840caf"),
              f"Rifle-{name} candidate patch changed")
    native = h.load(crosscheck)
    h.require(sha(crosscheck).startswith(crosscheck_prefix) and native["after"].startswith(expected_rules) and
              native["before"].startswith("d9bca9e2fa09800d"), f"Rifle-{name} native crosscheck changed")
    changed = receipt["files"]
    h.require(len(changed) == (12 if name == "05" else 13), f"Rifle-{name} package size changed")
    for rel, digests in changed.items():
        base_path = BASE / rel
        source = coverage / "after" / rel
        h.require(base_path.is_file() and sha(base_path) == digests["before"], f"Rifle-{name} stock hash mismatch: {rel}")
        h.require(source.is_file() and sha(source) == digests["after"], f"Rifle-{name} after hash mismatch: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    if not output.exists():
        shutil.copytree(BASE, output)
        h.require(not any(p.is_symlink() for p in output.rglob("*")), f"Rifle-{name} clone contains linked paths")
        for rel in sorted(changed):
            target = output / rel
            h.require(target.is_file() and not target.is_symlink(), f"Rifle-{name} target is not private: {rel}")
            shutil.copy2(coverage / "after" / rel, target)
    candidate_yaml = tree_hashes(output / "mods" / "cameo", "*.yaml")
    h.require(set(candidate_yaml) == set(baseline_yaml), f"Rifle-{name} YAML inventory changed")
    actual = {rel for rel in baseline_yaml if baseline_yaml[rel] != candidate_yaml[rel]}
    expected = {Path(rel).relative_to("mods/cameo").as_posix() for rel in changed}
    h.require(actual == expected, f"Rifle-{name} has unexpected YAML deltas: {sorted(actual ^ expected)}")
    h.require(tree_hashes(output, "OpenRA*.dll") == baseline_dll, f"Rifle-{name} DLL files changed")
    h.arena.DEV = output
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    h.require(rules_hash == expected_rules and dll_hash == DLL,
              f"Rifle-{name} runtime fingerprint changed: {rules_hash} / {dll_hash}")
    report = dict(status=f"verified private rifle-{name} complete package", baseline_runtime=str(BASE),
        candidate_runtime=str(output), rules_hash=rules_hash, expected_rules_hash=expected_rules,
        dll_hash=dll_hash, changed_yaml_count=len(actual),
        changed_yaml_paths=sorted("mods/cameo/" + rel for rel in actual),
        patch=receipt["patch"], packet_receipt_sha256=sha(receipt_path),
        native_crosscheck_sha256=sha(crosscheck))
    h.dump(HERE / f"rifle-compact-{name}-runtime.json", report)
    return dict(name=name, runtime=str(output), rules_hash=rules_hash, dll_hash=dll_hash,
                changed_yaml_count=len(actual), crosscheck_sha256=sha(crosscheck),
                provenance="independent complete after tree copied from stock")


def stage_plan():
    h.require(not SOURCE_PLAN.exists() and not PLAN_DIR.exists(), "Rifle compact plan output already exists")
    pair_path, stance_path, safety_path, ids_path = (COVERAGE / x for x in
        ("pairs.csv", "stances.csv", "safety.csv", "ids.txt"))
    h.require(sha(pair_path).startswith("1c27646733f6"), "Rifle compact pair input changed")
    with pair_path.open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with stance_path.open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    with safety_path.open(encoding="utf-8-sig", newline="") as f:
        safety_rows = list(csv.DictReader(f))
    ids = [x.strip().lower() for x in ids_path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    h.require(len(pairs) == len(stance_rows) == 17 and len(ids) == len(set(ids)),
              "Rifle compact input counts changed")
    h.require(set(ids) <= {row["actor"] for row in safety_rows} and
              all(row["products"] == row["possible_hazards"] == row["applicable_triggers"] == "[]"
                  for row in safety_rows), "Rifle compact safety scope changed")
    stances = {}
    for row in stance_rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        h.require(key not in stances and row["subject_stance"] == row["opponent_stance"] == "AttackAnything" and
                  row["baseline"] == "04", f"Rifle compact stance row changed: {key}")
        stances[key] = row
    pair_keys = {(row["actor_id"], row["opponent"], row["role"]) for row in pairs}
    h.require(pair_keys == set(stances), "Rifle compact pair and stance keys differ")

    locked.configure()
    h.plan(SimpleNamespace(actors=ACTORS, ids=None, ids_file=ids_path, pairs=pair_path,
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=SOURCE_PLAN))
    source, source_sha = h.read_plan(SOURCE_PLAN)
    h.require(not source["skipped"], f"Rifle compact skipped pairs: {source['skipped']}")
    h.require(sum(len(batch["records"]) for batch in source["batches"]) == 68,
              "Rifle compact plan does not contain all 17 curated pairs across four starts")
    seen = set()
    for batch in source["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stances and record["case"] == "both_ai", f"Unexpected compact plan row: {key}")
            stance = stances[key]
            record["subject_stance"] = stance["subject_stance"]
            record["opponent_stance"] = stance["opponent_stance"]
            record["stance_case"] = stance["case"]
            seen.add(key)
    h.require(seen == set(stances), "Rifle compact source plan lost curated pairs")
    source["sha256"] = h.digest(source)
    h.dump(SOURCE_PLAN / "plan.json", source)
    m.mixed_plan(SOURCE_PLAN, PLAN_DIR)
    plan, plan_sha = h.read_plan(PLAN_DIR)
    h.require(len(plan["batches"]) == 1 and len(plan["batches"][0]["records"]) == 68,
              "Rifle compact must be one 68-round map")
    packed = plan["batches"][0]["records"]
    h.require([r["orientation"] for r in packed[:4]] == [1, -1, 1, -1] and
              all(r["gap"] in (4, 12) and r["subject_stance"] == r["opponent_stance"] == "AttackAnything"
                  for r in packed), "Rifle compact control order or stance changed")
    return dict(source_plan_sha256=source_sha, packed_plan_sha256=plan_sha,
        input_hashes={name: sha(COVERAGE / name) for name in ("pairs.csv", "stances.csv", "safety.csv", "ids.txt")},
        pairs=len(stances), rounds=len(packed), units_per_round=[sum(r["count"] + r["enemy_count"]
            for r in packed[i:i+1]) for i in range(68)])


def main():
    h.require(not OUT.exists(), "Rifle compact preflight already exists")
    h.require(sha(ROOT / "foreman" / "rifle-escort-04-native-crosscheck.json").startswith("b3857f5c9bf3"),
              "Rifle-04 native confirmation changed")
    arm_info = [stage_arm(*arm) for arm in ARMS]
    plan_info = stage_plan()
    report = dict(status="verified independent compact-04/05/06 three-arm plans and runtimes",
        seed=SEED, cap_ticks=1250, input_plan=plan_info, arms=arm_info,
        meaning="04 is the first matched arm; 05 and 06 are independent complete packages from stock, never stacked.")
    h.dump(OUT, report)
    print(f"Rifle compact ready: 17 pairs, 68 rounds per arm, seed {SEED}; rules " +
          ", ".join(a["rules_hash"] for a in arm_info))


if __name__ == "__main__":
    main()
