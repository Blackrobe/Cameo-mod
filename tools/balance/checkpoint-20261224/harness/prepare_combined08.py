"""Offline-check the combined-08 stock-only field plan."""
import hashlib
from pathlib import Path

import arena_batch as h
import run_combined08 as field

HERE = Path(__file__).resolve().parent
OUT = HERE / "combined-08-plan-preflight.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not OUT.exists(), "Combined-08 plan preflight already exists")
    field.configure()
    runner = field.runner
    plan, plan_sha = runner.prepare_plan()
    records = plan["batches"][0]["records"]
    runner.RECORDS = records
    runner.PLAN_SHA = plan_sha
    h.require(len(plan["batches"]) == 1 and len(records) == 32,
              "Combined-08 must be one 32-case stock map")
    units = sum(len(r["team_case"]["a"]) + len(r["team_case"]["b"]) for r in records)
    h.require(units == 248 and all(r["team_case"]["cap_ticks"] == 1750 for r in records),
              "Combined-08 composition or cap changed")
    adapter = h.load(field.COVERAGE / "adapter.json")
    field_json = h.load(field.COVERAGE / "field.json")
    h.require("Native stock combat profiles only" in adapter["scope"] and
              "Exclude Tiberium on every tile" in adapter["scope"], "Combined-08 scope changed")
    h.require(all(r["team_case"]["owner_a"] and r["team_case"]["owner_b"] for r in records),
              "Combined-08 owner set is incomplete")
    rendered = runner.render([runner.fixture(r) for r in records])
    h.require(rendered.count("UNIT_INIT") == 1 and rendered.count("TRACE_FINAL_STATUS") == 1,
              "Combined-08 trace contract changed")
    report = dict(status="verified combined-08 native stock plan", seed=880608,
        cap_ticks=1750, plan_sha256=plan_sha, cases=32, units=units,
        input_hashes=runner.INPUT_HASHES, adapter_sha256=sha(field.COVERAGE / "adapter.json"),
        field_sha256=sha(field.COVERAGE / "field.json"), scope=field_json["scope"],
        rules_hash=runner.EXPECTED_RULES_HASH, dll_hash=runner.EXPECTED_DLL_HASH,
        stance="AttackAnything both sides", human_arm=None)
    h.dump(OUT, report)
    print(f"combined-08 ready: 32 cases / 248 units, stock, seed 880608, plan {plan_sha}")


if __name__ == "__main__":
    main()
