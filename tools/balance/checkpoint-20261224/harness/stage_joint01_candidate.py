"""Stage the isolated joint-01 candidate from the frozen DEV baseline."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
OUT = HERE / "joint-01-candidate-dev"
INPUT = HERE.parent / "combat-coverage" / "joint-01"
EXPECTED_RULES = "974c26731f7ff901"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob("*.yaml")) if p.is_file()}


def dll_hashes(root):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob("OpenRA*.dll")) if p.is_file()}


def main():
    h.require(BASE.is_dir() and not OUT.exists(), "Missing frozen baseline or output already exists")
    receipt = json.loads((INPUT / "receipt.json").read_text(encoding="utf-8-sig"))
    h.require(receipt["arm"] == "joint" and receipt["forward"] is True and receipt["reverse"] is True,
              "Unexpected joint-01 arm direction or order")
    h.require(len(receipt["files"]) == 12, "Joint-01 must contain exactly twelve YAML overlays")
    for rel, record in receipt["files"].items():
        h.require(sha(BASE / rel) == record["before"], f"Baseline source mismatch: {rel}")
        h.require(sha(INPUT / "after" / rel) == record["after"], f"Frozen candidate mismatch: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo")
    baseline_dlls = dll_hashes(BASE)
    shutil.copytree(BASE, OUT, copy_function=shutil.copy2)
    h.require(OUT.is_dir(), "Candidate copy did not complete")
    for rel, record in receipt["files"].items():
        source = INPUT / "after" / rel
        target = OUT / rel
        h.require(target.is_file(), f"Candidate destination missing: {rel}")
        h.require(not target.is_symlink() and not (hasattr(target, "is_junction") and target.is_junction()),
                  f"Candidate YAML is linked instead of physically copied: {rel}")
        shutil.copy2(source, target)
        h.require(sha(target) == record["after"], f"Candidate copy mismatch: {rel}")

    candidate_yaml = tree_hashes(OUT / "mods" / "cameo")
    h.require(set(baseline_yaml) == set(candidate_yaml), "Candidate YAML inventory differs from baseline")
    actual = sorted(rel for rel in baseline_yaml if baseline_yaml[rel] != candidate_yaml[rel])
    expected = sorted(Path(rel).relative_to("mods/cameo").as_posix() for rel in receipt["files"])
    h.require(actual == expected, f"Unexpected YAML differences: {sorted(set(actual) ^ set(expected))}")
    candidate_dlls = dll_hashes(OUT)
    h.require(candidate_dlls == baseline_dlls, "Candidate DLL hashes differ from frozen baseline")

    locked.configure()
    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash.startswith(EXPECTED_RULES), f"Unexpected candidate rules hash: {rules_hash}")
    result = dict(status="verified isolated joint-01 trial runtime", baseline_runtime=str(BASE),
        candidate_runtime=str(OUT), expected_rules_hash=EXPECTED_RULES, rules_hash=rules_hash,
        dll_hash=dll_hash, yaml_overlay_count=len(actual), yaml_differences=["mods/cameo/" + p for p in actual],
        unchanged_dll_count=len(candidate_dlls), receipt_sha256=sha(INPUT / "receipt.json"),
        order_json_sha256=sha(INPUT / "order.json"), source_patch_sha256=receipt["patch"])
    h.dump(HERE / "joint-01-candidate-runtime.json", result)
    print(f"joint-01 candidate verified: rules {rules_hash}, 12 YAMLs, DLLs unchanged")


if __name__ == "__main__":
    main()
