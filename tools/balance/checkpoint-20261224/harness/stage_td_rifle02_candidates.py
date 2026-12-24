"""Stage two independent private TD Rifle02 runtimes from the stock baseline."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import army_trial

HERE = Path(__file__).resolve().parent
BASE = HERE / "lean-baseline"
COVERAGE = HERE.parent / "combat-coverage"
FOREMAN = HERE.parent / "foreman"
PROBES = json.loads((FOREMAN / "td02-native-probes.json").read_text(encoding="utf-8-sig"))["arms"]
ARMS = {
    "flat": dict(out=HERE / "td-rifle-02-flat-dev", source=FOREMAN / "td02-flat-private" / "mods",
                 receipt=COVERAGE / "td-rifle-02-flat" / "receipt.json"),
    "pct": dict(out=HERE / "td-rifle-02-pct-dev", source=FOREMAN / "td02-pct-private" / "mods",
                receipt=COVERAGE / "td-rifle-02-pct" / "receipt.json"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {str(p.relative_to(root)).replace("\\", "/"): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def stage(name, spec):
    receipt = json.loads(spec["receipt"].read_text(encoding="utf-8-sig"))
    h.require(receipt["arm"] == name and len(receipt["files"]) == 4,
              f"Unexpected TD Rifle02 {name} receipt")
    out, source = spec["out"], spec["source"]
    h.require(BASE.is_dir() and source.is_dir(), f"Missing TD Rifle02 {name} baseline/overlay")
    fresh = not out.exists()
    for rel, hashes in receipt["files"].items():
        h.require(sha(BASE / rel) == hashes["before"], f"TD Rifle02 {name} baseline mismatch: {rel}")
        source_rel = Path(rel).relative_to("mods")
        h.require(sha(source / source_rel) == hashes["after"], f"TD Rifle02 {name} overlay mismatch: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    if fresh:
        shutil.copytree(BASE, out)
    else:
        h.require(out.is_dir(), f"TD Rifle02 {name} runtime path is not a directory")
    h.require(not any(p.is_symlink() for p in out.rglob("*")), f"TD Rifle02 {name} clone contains links")
    for rel in sorted(receipt["files"]):
        target = out / rel
        source_rel = Path(rel).relative_to("mods")
        h.require(target.is_file() and not target.is_symlink(), f"TD Rifle02 {name} target is not private: {rel}")
        if fresh:
            shutil.copy2(source / source_rel, target)
        else:
            h.require(sha(target) == receipt["files"][rel]["after"],
                      f"Existing TD Rifle02 {name} overlay differs: {rel}")
    candidate_yaml = tree_hashes(out / "mods" / "cameo", "*.yaml")
    h.require(set(baseline_yaml) == set(candidate_yaml), f"TD Rifle02 {name} YAML inventory changed")
    actual = {p for p in baseline_yaml if baseline_yaml[p] != candidate_yaml[p]}
    expected = {Path(rel).relative_to("mods/cameo").as_posix() for rel in receipt["files"]}
    h.require(actual == expected, f"TD Rifle02 {name} unexpected YAML differences: {sorted(actual ^ expected)}")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    candidate_dll = tree_hashes(out, "OpenRA*.dll")
    h.require(baseline_dll == candidate_dll, f"TD Rifle02 {name} DLLs changed")
    for rel, hashes in receipt["files"].items():
        h.require(sha(out / rel) == hashes["after"], f"TD Rifle02 {name} runtime overlay mismatch: {rel}")
    h.arena.DEV = out
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    arm_probe = PROBES[name]
    h.require(rules_hash == arm_probe["trial"][:16], f"TD Rifle02 {name} probe rules mismatch")
    h.require(dll_hash == arm_probe.get("dll", dll_hash), f"TD Rifle02 {name} DLL probe mismatch")
    result = dict(status="verified private runtime", arm=name, baseline_runtime=str(BASE),
        candidate_runtime=str(out), source_overlay=str(source), source_receipt=str(spec["receipt"]),
        patch_sha256=receipt["patch"], rules_hash=rules_hash, dll_hash=dll_hash,
        yaml_differences={rel: dict(before=meta["before"], after=meta["after"])
                          for rel, meta in sorted(receipt["files"].items())},
        actual_yaml_differences=sorted("mods/cameo/" + p for p in actual),
        identical_dll_count=len(candidate_dll))
    h.dump(HERE / f"td-rifle-02-{name}-runtime.json", result)
    print(f"verified TD Rifle02 {name}: {len(actual)} YAMLs, rules {rules_hash}, DLL {dll_hash}")


def main():
    for name, spec in ARMS.items():
        stage(name, spec)


if __name__ == "__main__":
    main()
