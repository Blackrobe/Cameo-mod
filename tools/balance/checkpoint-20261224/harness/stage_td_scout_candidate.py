"""Clone a private TD Scout candidate runtime and overlay only its four frozen YAMLs."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
OUT = HERE / "td-scout-01-candidate-dev"
SOURCE = HERE.parent / "combat-coverage" / "td-scout-01"
RECEIPT = SOURCE / "receipt.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {str(p.relative_to(root)).replace("\\", "/"): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def main():
    h.require(BASE.is_dir() and SOURCE.is_dir(), "Missing baseline or frozen candidate package")
    h.require(not OUT.exists() or OUT.is_dir(), "Candidate runtime path is not a directory")
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8-sig"))
    expected_paths = set(receipt["files"])
    h.require(len(expected_paths) == 4, "Expected exactly four TD Scout YAML overrides")
    for rel, hashes in receipt["files"].items():
        h.require(sha(BASE / rel) == hashes["before"], f"Baseline file changed: {rel}")
        h.require(sha(SOURCE / "after" / rel) == hashes["after"], f"Frozen candidate changed: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    fresh = not OUT.exists()
    if fresh:
        shutil.copytree(BASE, OUT)
    h.require(not any(p.is_symlink() for p in OUT.rglob("*")), "Candidate clone contains linked paths")
    for rel in sorted(expected_paths):
        target = OUT / rel
        h.require(target.is_file() and not target.is_symlink(), f"Override destination is not privately owned: {rel}")
        if fresh:
            shutil.copy2(SOURCE / "after" / rel, target)

    candidate_yaml = tree_hashes(OUT / "mods" / "cameo", "*.yaml")
    h.require(set(baseline_yaml) == set(candidate_yaml), "Candidate YAML inventory changed")
    actual = {p for p in baseline_yaml if baseline_yaml[p] != candidate_yaml[p]}
    expected = {Path(p).relative_to("mods/cameo").as_posix() for p in expected_paths}
    h.require(actual == expected, f"Unexpected active YAML differences: {sorted(actual ^ expected)}")
    for rel, hashes in receipt["files"].items():
        h.require(sha(OUT / rel) == hashes["after"], f"Candidate overlay mismatch: {rel}")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    candidate_dll = tree_hashes(OUT, "OpenRA*.dll")
    h.require(baseline_dll == candidate_dll, "Candidate DLLs differ from baseline")
    for name in ("mods/cameo/mod.yaml", "mods/cameo-dev/mod.yaml"):
        if (BASE / name).exists():
            h.require(sha(BASE / name) == sha(OUT / name), f"Mod manifest changed: {name}")

    import army_trial
    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    manifest = dict(status="verified", baseline_runtime=str(BASE), candidate_runtime=str(OUT),
                    source_receipt=str(RECEIPT), source_patch_sha256=receipt["patch"],
                    rules_hash=rules_hash, dll_hash=dll_hash,
                    yaml_differences={rel: dict(before=meta["before"], after=meta["after"])
                                      for rel, meta in sorted(receipt["files"].items())},
                    actual_yaml_differences=sorted("mods/cameo/" + p for p in actual),
                    unchanged_dll_count=len(candidate_dll), source_overlay_verified=True)
    h.dump(HERE / "td-scout-01-candidate-runtime.json", manifest)
    print(f"verified private TD candidate: {len(actual)} YAMLs, {len(candidate_dll)} identical DLLs; "
          f"rules {rules_hash}; DLL {dll_hash}")


if __name__ == "__main__":
    main()
