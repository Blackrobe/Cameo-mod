"""Stage the isolated Army-05 candidate on a private runtime copy."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import army_trial

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = HERE / "lean-baseline"
COVERAGE = ROOT / "combat-coverage" / "army-05"
FOREMAN = ROOT / "foreman" / "army05-isolation.json"
OUT = HERE / "army-05-candidate-dev"
EXPECTED_RULES = "c8dda17e2d555f845631643f5b56743e20d7c2afbc5d41ded4d3e68e45287da9"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def main():
    h.require(BASE.is_dir() and not OUT.exists(), "Missing baseline or Army-05 output already exists")
    h.require(sha(FOREMAN).startswith("7a3ca46577ad"), "Army-05 isolation approval changed")
    approval = h.load(FOREMAN)
    receipt = h.load(COVERAGE / "receipt.json")
    h.require(receipt["patch"] == approval["patch"], "Army-05 packet patch differs from approval")
    changed = approval["delta05"]
    h.require(set(changed) == {
        "mods/cameo/ContentPacks/ArmyMen/yaml/infantry.yaml",
        "mods/cameo/ContentPacks/ArmyMen/yaml/weapons.yaml"}, "Unexpected Army-05 file scope")
    for rel, hashes in changed.items():
        source = COVERAGE / "after" / rel
        h.require(receipt["files"][rel]["after"] == hashes["after"],
                  f"Army-05 receipt output differs from approval: {rel}")
        h.require(sha(BASE / rel) == hashes["before"], f"Army-05 baseline file changed: {rel}")
        h.require(sha(source) == hashes["after"], f"Army-05 candidate file changed: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    shutil.copytree(BASE, OUT)
    h.require(not any(p.is_symlink() for p in OUT.rglob("*")), "Army-05 clone contains linked paths")
    for rel in sorted(changed):
        target = OUT / rel
        h.require(target.is_file() and not target.is_symlink(), f"Army-05 target not privately owned: {rel}")
        shutil.copy2(COVERAGE / "after" / rel, target)

    candidate_yaml = tree_hashes(OUT / "mods" / "cameo", "*.yaml")
    h.require(set(candidate_yaml) == set(baseline_yaml), "Army-05 YAML inventory changed")
    actual = {rel for rel in baseline_yaml if baseline_yaml[rel] != candidate_yaml[rel]}
    expected = {Path(rel).relative_to("mods/cameo").as_posix() for rel in changed}
    h.require(actual == expected, f"Unexpected Army-05 YAML differences: {sorted(actual ^ expected)}")
    h.require(tree_hashes(OUT, "OpenRA*.dll") == baseline_dll, "Army-05 candidate DLLs changed")

    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    h.require(rules_hash == EXPECTED_RULES[:16], f"Army-05 rules hash mismatch: {rules_hash}")
    h.require(dll_hash == EXPECTED_DLL, f"Army-05 DLL hash mismatch: {dll_hash}")
    report = dict(status="verified private Army-05 candidate runtime", baseline_runtime=str(BASE),
        candidate_runtime=str(OUT), expected_rules_hash=EXPECTED_RULES, rules_hash=rules_hash,
        dll_hash=dll_hash, changed_yaml_count=len(actual),
        changed_yaml_paths=sorted("mods/cameo/" + rel for rel in actual),
        differences={rel: dict(before=v["before"], after=v["after"]) for rel, v in sorted(changed.items())},
        foreman_isolation_sha256=sha(FOREMAN), packet_receipt_sha256=sha(COVERAGE / "receipt.json"),
        limit=approval["limit"])
    h.dump(HERE / "army-05-candidate-runtime.json", report)
    print(f"Army-05 candidate verified: {rules_hash}, two YAMLs, unchanged DLL {dll_hash}")


if __name__ == "__main__":
    main()
