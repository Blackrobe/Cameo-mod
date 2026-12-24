"""Stage the isolated joint-02 candidate over frozen lean stock."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
OUT = HERE / "joint-02-candidate-dev"
INPUT = HERE.parent / "combat-coverage" / "joint-02"
FOREMAN = HERE.parent / "foreman" / "joint-02-native-crosscheck.json"
EXPECTED_RULES = "3557de8cce9089a3"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def yaml_hashes(root):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob("*.yaml")) if p.is_file()}


def dll_hashes(root):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob("OpenRA*.dll")) if p.is_file()}


def main():
    h.require(BASE.is_dir() and not OUT.exists(), "Missing frozen stock or candidate output already exists")
    receipt = json.loads((INPUT / "receipt.json").read_text(encoding="utf-8-sig"))
    order = json.loads((INPUT / "order.json").read_text(encoding="utf-8-sig"))
    h.require(receipt["forward"] is True and receipt["reverse"] is True and len(receipt["files"]) == 8,
              "Joint-02 candidate receipt scope mismatch")
    h.require(sha(FOREMAN).startswith("7de63e0a5d06"), "Native crosscheck changed")
    for rel, info in receipt["files"].items():
        h.require(sha(BASE / rel) == info["before"], f"Stock file mismatch: {rel}")
        h.require(sha(INPUT / "after" / rel) == info["after"], f"Candidate input mismatch: {rel}")

    baseline_yaml = yaml_hashes(BASE / "mods" / "cameo")
    baseline_dll = dll_hashes(BASE)
    shutil.copytree(BASE, OUT, copy_function=shutil.copy2)
    for rel, info in receipt["files"].items():
        target = OUT / rel
        h.require(target.is_file() and not target.is_symlink() and
                  not (hasattr(target, "is_junction") and target.is_junction()),
                  f"Candidate destination is not an independent file: {rel}")
        shutil.copy2(INPUT / "after" / rel, target)
        h.require(sha(target) == info["after"], f"Candidate overlay mismatch: {rel}")
    current_yaml = yaml_hashes(OUT / "mods" / "cameo")
    h.require(set(baseline_yaml) == set(current_yaml), "Candidate YAML inventory differs from stock")
    changed = sorted(rel for rel in baseline_yaml if baseline_yaml[rel] != current_yaml[rel])
    expected = sorted(Path(rel).relative_to("mods/cameo").as_posix() for rel in receipt["files"])
    h.require(changed == expected, f"Unexpected YAML differences: {sorted(set(changed) ^ set(expected))}")
    current_dll = dll_hashes(OUT)
    h.require(current_dll == baseline_dll, "Candidate DLLs differ from stock")

    locked.configure()
    h.arena.DEV = OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash.startswith(EXPECTED_RULES), f"Unexpected candidate runtime rules {rules_hash}")
    report = dict(status="verified isolated joint-02 candidate runtime", baseline_runtime=str(BASE),
        candidate_runtime=str(OUT), expected_rules_hash=EXPECTED_RULES, rules_hash=rules_hash,
        dll_hash=dll_hash, overlay_count=len(changed), changed_yaml=["mods/cameo/" + p for p in changed],
        unchanged_dll_count=len(current_dll), receipt_sha256=sha(INPUT / "receipt.json"),
        order_json_sha256=sha(INPUT / "order.json"), crosscheck_sha256=sha(FOREMAN),
        arm=receipt["head"], planned_seed=880912)
    h.dump(HERE / "joint-02-candidate-runtime.json", report)
    print(f"joint-02 candidate verified: rules {rules_hash}; 8 YAMLs; DLLs unchanged")


if __name__ == "__main__":
    main()
