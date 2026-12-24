"""Stage the private, trial-only Army + CABAL candidate runtime."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import army_trial

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
INPUT = HERE.parent / "foreman" / "army-cabal-01-input"
CHECK = INPUT / "lite-check.json"
OUT = HERE / "army-cabal-01-candidate-dev"
EXPECTED_RULES = "736e68b19583aa94f6a2fa4c20c227dae76fc44905ed484765087a2e1e004284"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {str(p.relative_to(root)).replace("\\", "/"): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def main():
    h.require(BASE.is_dir() and not OUT.exists(), "Missing baseline or candidate output already exists")
    check = json.loads(CHECK.read_text(encoding="utf-8-sig"))
    changed = check["delta"]
    h.require(len(changed) == 3, "Expected exactly three source YAML changes")
    for rel, digests in changed.items():
        h.require(sha(BASE / rel) == digests["before"], f"Baseline hash mismatch: {rel}")
        h.require(sha(INPUT / "mods" / rel.removeprefix("mods/")) == digests["after"],
                  f"Candidate input hash mismatch: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    shutil.copytree(BASE, OUT)
    h.require(not any(p.is_symlink() for p in OUT.rglob("*")), "Candidate clone contains linked paths")
    for rel in changed:
        source = INPUT / "mods" / rel.removeprefix("mods/")
        target = OUT / rel
        h.require(target.is_file() and not target.is_symlink(), f"Candidate destination is not private: {rel}")
        shutil.copy2(source, target)

    candidate_yaml = tree_hashes(OUT / "mods" / "cameo", "*.yaml")
    h.require(set(baseline_yaml) == set(candidate_yaml), "Candidate YAML inventory changed")
    actual = sorted(p for p in baseline_yaml if baseline_yaml[p] != candidate_yaml[p])
    expected = sorted(Path(rel).relative_to("mods/cameo").as_posix() for rel in changed)
    h.require(actual == expected, f"Unexpected candidate YAML differences: {sorted(set(actual) ^ set(expected))}")
    for rel, digests in changed.items():
        h.require(sha(OUT / rel) == digests["after"], f"Candidate overlay mismatch: {rel}")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    candidate_dll = tree_hashes(OUT, "OpenRA*.dll")
    h.require(baseline_dll == candidate_dll, "Candidate DLLs differ from baseline")

    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    h.require(EXPECTED_RULES.startswith(rules_hash), f"Candidate runtime hash mismatch: {rules_hash}")
    result = dict(status="verified private Army + CABAL trial runtime", baseline_runtime=str(BASE),
        candidate_runtime=str(OUT), expected_rules_hash=EXPECTED_RULES, rules_hash=rules_hash,
        dll_hash=dll_hash, lite_check_sha256=sha(CHECK), changes={rel: dict(before=v["before"], after=v["after"])
        for rel, v in sorted(changed.items())}, actual_yaml_differences=["mods/cameo/" + p for p in actual],
        unchanged_dll_count=len(candidate_dll), native_preflight_sha256=sha(HERE.parent / "foreman" / "army-cabal-native-01.json"))
    h.dump(HERE / "army-cabal-01-candidate-runtime.json", result)
    print(f"verified candidate runtime {rules_hash}; three YAMLs; unchanged DLL {dll_hash}")


if __name__ == "__main__":
    main()
