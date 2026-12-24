"""Create a private runtime with only the approved rifle-escort-04 overlays."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import army_trial

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
COVERAGE = HERE.parent / "combat-coverage" / "rifle-escort-04"
OUT = HERE / "rifle-escort-04-candidate-dev"
EXPECTED_RULES = "cdd205a38774b6782854b9337a7f2c3b9161b19e1c22280036c5bb31aae6519d"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def main():
    h.require(BASE.is_dir() and not OUT.exists(), "Missing baseline or candidate output already exists")
    receipt = json.loads((COVERAGE / "receipt.json").read_text(encoding="utf-8-sig"))
    crosscheck = json.loads((HERE.parent / "foreman" / "rifle-escort-04-native-crosscheck.json").read_text(encoding="utf-8-sig"))
    h.require(receipt["patch"] == "127f826572b72df0fd61f382bc8bcd27ad2504f887f16aec98cf0d18fda227f9",
              "Rifle-escort patch provenance mismatch")
    h.require(crosscheck["after"] == EXPECTED_RULES and crosscheck["before"].startswith("d9bca9e2fa09800d"),
              "Rifle-escort native crosscheck fingerprint mismatch")

    for rel, hashes in receipt["files"].items():
        source = COVERAGE / "after" / rel
        h.require(sha(BASE / rel) == hashes["before"], f"Baseline file differs: {rel}")
        h.require(sha(source) == hashes["after"], f"Candidate source differs: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    shutil.copytree(BASE, OUT)
    h.require(not any(p.is_symlink() for p in OUT.rglob("*")), "Candidate clone contains linked paths")
    for rel, hashes in sorted(receipt["files"].items()):
        target = OUT / rel
        h.require(target.is_file() and not target.is_symlink(), f"Candidate target is not private: {rel}")
        shutil.copy2(COVERAGE / "after" / rel, target)

    candidate_yaml = tree_hashes(OUT / "mods" / "cameo", "*.yaml")
    h.require(set(baseline_yaml) == set(candidate_yaml), "Candidate YAML inventory changed")
    actual = {rel for rel in baseline_yaml if baseline_yaml[rel] != candidate_yaml[rel]}
    expected = {Path(rel).relative_to("mods/cameo").as_posix() for rel in receipt["files"]}
    h.require(actual == expected, f"Unexpected candidate YAML differences: {sorted(actual ^ expected)}")
    for rel, hashes in receipt["files"].items():
        h.require(sha(OUT / rel) == hashes["after"], f"Candidate copy hash mismatch: {rel}")
    h.require(tree_hashes(OUT, "OpenRA*.dll") == baseline_dll, "Candidate DLLs differ from baseline")

    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    h.require(EXPECTED_RULES.startswith(rules_hash), "Candidate effective rules hash mismatch")
    report = dict(status="verified private candidate runtime", baseline_runtime=str(BASE),
        candidate_runtime=str(OUT), expected_rules_hash=EXPECTED_RULES, rules_hash=rules_hash,
        dll_hash=dll_hash, patch_sha256=receipt["patch"], changed_yaml_count=len(actual),
        changed_yaml_paths=sorted("mods/cameo/" + rel for rel in actual),
        yaml_differences={rel: dict(before=hashes["before"], after=hashes["after"])
                          for rel, hashes in sorted(receipt["files"].items())},
        unchanged_dll_count=len(baseline_dll), native_crosscheck_sha256=sha(HERE.parent / "foreman" / "rifle-escort-04-native-crosscheck.json"))
    h.dump(HERE / "rifle-escort-04-candidate-runtime.json", report)
    print(f"Rifle-escort candidate verified: {len(actual)} YAMLs, rules {rules_hash}, DLL {dll_hash}")


if __name__ == "__main__":
    main()
