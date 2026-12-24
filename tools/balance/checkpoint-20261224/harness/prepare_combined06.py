"""Offline validation and rendering for the combined-06 treatment."""
import hashlib
from pathlib import Path

import arena_batch as h
import run_combined06 as field

HERE = Path(__file__).resolve().parent
OUT = HERE / "combined-06-plan-preflight.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not OUT.exists(), "Combined-06 plan preflight already exists")
    field.configure()
    runner = field.runner
    plan, plan_sha = runner.prepare_plan()
    h.require(len(plan["batches"]) == 1 and len(plan["batches"][0]["records"]) == 16,
              "Combined-06 must be one 16-case serial map")
    records = plan["batches"][0]["records"]
    runner.RECORDS = records
    runner.PLAN_SHA = plan_sha
    units = sum(len(r["team_case"]["a"]) + len(r["team_case"]["b"]) for r in records)
    h.require(units == 224, f"Combined-06 fixture units changed: {units}")
    h.require(all(r["team_case"]["cap_ticks"] == 1750 for r in records), "Combined-06 cap changed")
    h.require(all(r["team_case"]["owner_a"] == "cabal" and r["team_case"]["owner_b"] == "scrin"
                  for r in records), "Combined-06 owner pair changed")
    h.require(all(not r["team_case"].get("ore", False) and not r["team_case"].get("tiberium", False)
                  for r in records), "Unexpected map resources")
    rendered = runner.render([runner.fixture(r) for r in records])
    h.require(rendered.count("UNIT_INIT") == 1 and rendered.count("TRACE_FINAL_STATUS") == 1,
              "Combined-06 trace contract changed")
    h.require("STANCE_TARGET" not in rendered and "AttackAnything" in rendered,
              "Combined-06 stance rendering mismatch")
    report = dict(status="verified combined-06 input, plan, and render", seed=880606,
        cap_ticks=1750, plan_sha256=plan_sha, plan_directory=str(runner.PLAN_DIR), cases=16,
        units=units, input_hashes=runner.INPUT_HASHES,
        input_snapshot=str(runner.COVERAGE), input_snapshot_adapter_sha256=sha(runner.COVERAGE / "adapter.json"),
        rendered_sha256=hashlib.sha256(rendered.encode()).hexdigest(), rules_hash=runner.EXPECTED_RULES_HASH,
        dll_hash=field.h.load(HERE / "combined-06-stage.json")["runtime"]["dll_hash"],
        foreman_preflight_sha256=field.h.load(HERE / "combined-06-stage.json")["foreman_preflight_sha256"])
    h.dump(OUT, report)
    print(f"combined-06 ready: {plan_sha}, 16 cases / 224 units, seed 880606")


if __name__ == "__main__":
    main()
