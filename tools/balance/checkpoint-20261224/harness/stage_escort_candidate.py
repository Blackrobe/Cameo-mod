"""Build the private, co-loaded escort armor + Flak candidate runtime."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import army_trial

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
COVERAGE = HERE.parent / "combat-coverage"
SOURCE_PACKAGES = ("escort-armor-01", "escort-flak-01")
OUT = HERE / "escort-probe-01-candidate-dev"
EXPECTED_RULES = "c79e68720cc9e7525071ccdd776d1847b15fd7aa0741668a6948da1be2d401ab"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {str(p.relative_to(root)).replace("\\", "/"): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def main():
    h.require(BASE.is_dir() and not OUT.exists(), "Missing escort baseline or candidate already exists")
    packages, combined = [], {}
    for name in SOURCE_PACKAGES:
        root = COVERAGE / name
        receipt = json.loads((root / "receipt.json").read_text(encoding="utf-8-sig"))
        h.require(receipt.get("approved_for_intake") is False, f"Unexpected escort package state: {name}")
        for rel, hashes in receipt["files"].items():
            h.require(rel not in combined, f"Overlapping co-loaded escort YAML path: {rel}")
            h.require(sha(BASE / rel) == hashes["before"], f"Escort baseline changed: {rel}")
            h.require(sha(root / "after" / rel) == hashes["after"], f"Escort candidate changed: {rel}")
            combined[rel] = dict(before=hashes["before"], after=hashes["after"], package=name)
        packages.append(dict(name=name, receipt_sha256=sha(root / "receipt.json"),
                             patch_sha256=receipt["patch"], file_count=len(receipt["files"])))
    h.require(len(combined) == 8, "Co-loaded escort candidate must change exactly eight distinct YAMLs")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    shutil.copytree(BASE, OUT)
    h.require(not any(p.is_symlink() for p in OUT.rglob("*")), "Escort candidate clone contains linked paths")
    for rel, meta in sorted(combined.items()):
        source = COVERAGE / meta["package"] / "after" / rel
        target = OUT / rel
        h.require(target.is_file() and not target.is_symlink(), f"Escort override destination is not private: {rel}")
        shutil.copy2(source, target)
    candidate_yaml = tree_hashes(OUT / "mods" / "cameo", "*.yaml")
    h.require(set(baseline_yaml) == set(candidate_yaml), "Escort candidate YAML inventory changed")
    actual = {p for p in baseline_yaml if baseline_yaml[p] != candidate_yaml[p]}
    expected = {Path(p).relative_to("mods/cameo").as_posix() for p in combined}
    h.require(actual == expected, f"Unexpected co-loaded escort YAML differences: {sorted(actual ^ expected)}")
    for rel, meta in combined.items():
        h.require(sha(OUT / rel) == meta["after"], f"Escort overlay mismatch: {rel}")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    candidate_dll = tree_hashes(OUT, "OpenRA*.dll")
    h.require(baseline_dll == candidate_dll, "Escort candidate DLLs differ from baseline")

    probe = json.loads((HERE.parent / "foreman" / "escort-probe-01-native.json").read_text(encoding="utf-8-sig"))
    h.require(probe["runtime"]["after"] == EXPECTED_RULES, "Foreman escort runtime hash mismatch")
    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    h.require(EXPECTED_RULES.startswith(rules_hash), "Co-loaded escort candidate fingerprint mismatch")
    manifest = dict(status="verified private co-loaded runtime", baseline_runtime=str(BASE),
        candidate_runtime=str(OUT), expected_rules_hash=EXPECTED_RULES,
        rules_hash=rules_hash, dll_hash=dll_hash, packages=packages,
        yaml_differences={rel: dict(before=meta["before"], after=meta["after"], package=meta["package"])
                          for rel, meta in sorted(combined.items())},
        actual_yaml_differences=sorted("mods/cameo/" + p for p in actual),
        unchanged_dll_count=len(candidate_dll), native_probe_sha256=sha(HERE.parent / "foreman" / "escort-probe-01-native.json"))
    h.dump(HERE / "escort-probe-01-candidate-runtime.json", manifest)
    print(f"verified private co-loaded escort candidate: {len(actual)} YAMLs, rules {rules_hash}, DLL {dll_hash}")


if __name__ == "__main__":
    main()
