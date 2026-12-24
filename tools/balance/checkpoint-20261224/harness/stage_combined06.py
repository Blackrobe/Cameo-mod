"""Stage private combined-06 inputs and the exact approved field-build-04 runtime."""
import hashlib
import json
import shutil
from pathlib import Path

import arena_batch as h
import army_trial

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = HERE / "lean-baseline"
SOURCE = ROOT / "combat-coverage" / "combined-06"
PREFLIGHT = ROOT / "foreman" / "combined6-preflight.json"
FIELD_ROOT = ROOT / "foreman" / "field-build-04"
MANIFEST = FIELD_ROOT / "manifest.json"
INPUT_OUT = HERE / "combined-06-input-snapshot"
RUNTIME_OUT = HERE / "combined-06-field-dev"
EXPECTED_PREFLIGHT_PREFIX = "af319edfe68e"
EXPECTED_MANIFEST = "4b700cf8bf727e8d204cbe45e3906abddf7731a36559e450aae993e7582ed262"
EXPECTED_RULES = "809ef3a6016d2bce392c450cbc7ea92ea2d92e5e7dcdba30ec3619e9f83f251e"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
FILES = ("acceptance.csv", "chemistry.csv", "field.json", "formation.csv",
         "purchases.csv", "readiness.csv", "teams.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root, pattern):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob(pattern)) if p.is_file()}


def stage_inputs(preflight):
    hashes = preflight["control_manifest"]
    h.require(set(hashes) == set(FILES), "Combined-06 frozen input list changed")
    adapter = {"files": hashes, "cases": int(preflight["cases"]),
               "actors": sum(int(v) for v in preflight["units"].values())}
    if not INPUT_OUT.exists():
        INPUT_OUT.mkdir()
        for name in FILES:
            source = SOURCE / name
            h.require(sha(source) == hashes[name], f"Combined-06 source hash mismatch: {name}")
            shutil.copy2(source, INPUT_OUT / name)
            h.require(sha(INPUT_OUT / name) == hashes[name], f"Combined-06 frozen copy mismatch: {name}")
        h.dump(INPUT_OUT / "adapter.json", adapter)
    else:
        expected_names = set(FILES) | {"adapter.json"}
        actual_names = {p.name for p in INPUT_OUT.iterdir() if p.is_file()}
        h.require(actual_names == expected_names, "Existing combined-06 snapshot inventory changed")
    for name in FILES:
        source = SOURCE / name
        h.require(sha(source) == hashes[name], f"Combined-06 source hash mismatch: {name}")
        h.require(sha(INPUT_OUT / name) == hashes[name], f"Combined-06 frozen copy mismatch: {name}")
    h.require(h.load(INPUT_OUT / "adapter.json") == adapter, "Existing combined-06 adapter changed")
    return adapter


def stage_runtime():
    h.require(BASE.is_dir() and not RUNTIME_OUT.exists(), "Missing lean baseline or runtime output already exists")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    h.require(sha(MANIFEST) == EXPECTED_MANIFEST, "Field-build-04 manifest changed")
    h.require(manifest["candidate_yaml"] == EXPECTED_RULES and manifest["dll"] == EXPECTED_DLL,
              "Field-build-04 candidate fingerprint differs from approval")
    paths = manifest["paths"]
    h.require(len(paths) == 12, "Expected exactly twelve field-build-04 YAML paths")
    for rel, digests in paths.items():
        target, source = BASE / rel, FIELD_ROOT / "after" / rel
        h.require(target.is_file() and sha(target) == digests["before"], f"Field baseline mismatch: {rel}")
        h.require(source.is_file() and sha(source) == digests["after"], f"Field candidate mismatch: {rel}")
        h.require(Path(rel).suffix.lower() == ".yaml", f"Non-YAML path in field candidate: {rel}")

    baseline_yaml = tree_hashes(BASE / "mods" / "cameo", "*.yaml")
    baseline_dll = tree_hashes(BASE, "OpenRA*.dll")
    shutil.copytree(BASE, RUNTIME_OUT)
    h.require(not any(p.is_symlink() for p in RUNTIME_OUT.rglob("*")), "Candidate clone contains linked paths")
    for rel in sorted(paths):
        target = RUNTIME_OUT / rel
        h.require(target.is_file() and not target.is_symlink(), f"Candidate path not private: {rel}")
        shutil.copy2(FIELD_ROOT / "after" / rel, target)

    candidate_yaml = tree_hashes(RUNTIME_OUT / "mods" / "cameo", "*.yaml")
    h.require(set(baseline_yaml) == set(candidate_yaml), "Candidate YAML inventory changed")
    actual = {rel for rel in baseline_yaml if baseline_yaml[rel] != candidate_yaml[rel]}
    expected = {Path(rel).relative_to("mods/cameo").as_posix() for rel in paths}
    h.require(actual == expected, f"Unexpected YAML deltas: {sorted(actual ^ expected)}")
    for rel, digests in paths.items():
        h.require(sha(RUNTIME_OUT / rel) == digests["after"], f"Candidate file hash mismatch: {rel}")
    h.require(tree_hashes(RUNTIME_OUT, "OpenRA*.dll") == baseline_dll, "Candidate DLL files changed")

    h.arena.DEV = RUNTIME_OUT
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = army_trial.runtime_fingerprint(h)
    h.require(rules_hash == EXPECTED_RULES[:16], f"Candidate runtime fingerprint mismatch: {rules_hash}")
    h.require(dll_hash == EXPECTED_DLL, f"Candidate DLL aggregate mismatch: {dll_hash}")
    return dict(baseline_runtime=str(BASE), runtime=str(RUNTIME_OUT),
        rules_hash=rules_hash, expected_rules_hash=EXPECTED_RULES,
        dll_hash=dll_hash, expected_dll_hash=EXPECTED_DLL,
        changed_yaml_count=len(actual), changed_paths=sorted("mods/cameo/" + rel for rel in actual),
        differences={rel: dict(before=v["before"], after=v["after"]) for rel, v in sorted(paths.items())},
        manifest_sha256=sha(MANIFEST))


def main():
    h.require(sha(PREFLIGHT).startswith(EXPECTED_PREFLIGHT_PREFIX), "Combined-06 foreman preflight changed")
    preflight = h.load(PREFLIGHT)
    h.require(preflight["control"] == "05fa4136801a76720e86772e232f7e9ffbc2ddd58e7ea9f81a6ee7581c75e9dc" and
              preflight["cases"] == 16 and sum(preflight["units"].values()) == 224,
              "Combined-06 plan scope changed")
    input_info = stage_inputs(preflight)
    runtime_info = stage_runtime()
    report = dict(status="verified private combined-06 inputs and field-build-04 runtime",
                  seed=880606, cases=16, unit_indices=224, cap_ticks=1750,
                  control_hash=preflight["control"], foreman_preflight_sha256=sha(PREFLIGHT),
                  input_snapshot=str(INPUT_OUT), input_hashes=input_info["files"],
                  adapter_sha256=sha(INPUT_OUT / "adapter.json"), runtime=runtime_info,
                  scope=preflight["limit"])
    h.dump(HERE / "combined-06-stage.json", report)
    print(f"combined-06 staged: 16 cases / 224 units, rules {runtime_info['rules_hash']}, DLL {runtime_info['dll_hash']}")


if __name__ == "__main__":
    main()
