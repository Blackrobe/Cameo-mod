"""Offline-check the combined-07 stock-only mixed team field plan."""
import hashlib
from pathlib import Path

import arena_batch as h
import run_combined07 as field

HERE = Path(__file__).resolve().parent
OUT = HERE / "combined-07-plan-preflight.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not OUT.exists(), "Combined-07 plan preflight already exists")
    field.configure()
    runner = field.runner
    plan, plan_sha = runner.prepare_plan()
    records = plan["batches"][0]["records"]
    h.require(len(plan["batches"]) == 1 and len(records) == 24, "Combined-07 must be one 24-case stock map")
    runner.RECORDS = records
    runner.PLAN_SHA = plan_sha
    units = sum(len(r["team_case"]["a"]) + len(r["team_case"]["b"]) for r in records)
    h.require(units == 180 and all(r["team_case"]["cap_ticks"] == 1750 for r in records),
              "Combined-07 composition or cap changed")
    h.require(all(r["team_case"]["owner_a"] == "scrin" and r["team_case"]["owner_b"] == "ts_gdi"
                  for r in records), "Combined-07 owner pair changed")
    field_json = h.load(field.COVERAGE / "field.json")
    h.require("Exclude Tiberium on every tile" in runner.h.load(field.COVERAGE / "adapter.json")["scope"],
              "Combined-07 dry-map requirement changed")
    safety = runner.h.read_actors(HERE / "actors-d3b167a46a47.csv")
    h.require(all(actor in safety and safety[actor]["arena"] != "none" for actor in
                  {spec["id"] for r in records for side in ("a", "b") for spec in r["team_case"][side]}),
              "Combined-07 actor ledger scope changed")
    rendered = runner.render([runner.fixture(r) for r in records])
    h.require(rendered.count("UNIT_INIT") == 1 and rendered.count("TRACE_FINAL_STATUS") == 1,
              "Combined-07 trace contract changed")
    report = dict(status="verified combined-07 stock-only field plan", seed=880607, cap_ticks=1750,
        plan_sha256=plan_sha, cases=24, units=units, input_hashes=runner.INPUT_HASHES,
        adapter_sha256=sha(field.COVERAGE / "adapter.json"), field_sha256=sha(field.COVERAGE / "field.json"),
        dry_scope=field_json["scope"], rules_hash=runner.EXPECTED_RULES_HASH,
        dll_hash=runner.EXPECTED_DLL_HASH, stance="AttackAnything both sides", human_arm=None)
    h.dump(OUT, report)
    print(f"combined-07 ready: 24 cases / 180 units, stock, seed 880607, plan {plan_sha}")


if __name__ == "__main__":
    main()
